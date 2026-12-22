"""De API in Docker achter de web-container: X-Forwarded-For en -Proto alleen van die container geloven.

Het adres van de web-container ligt niet vast (Docker deelt het uit, en na een update kan het een ander zijn). Daarom
zoeken we zijn naam op bij de DNS van Docker en onthouden we het antwoord even. Vroeger gold het hele compose-netwerk:
dan kon ook een andere container daarop, of de host, een adres van thuis voorwenden.

Bestaat de naam niet (een eigen compose-bestand met een andere proxy), dan geldt zoals vroeger het eigen netwerk; dat
staat dan in de log. Zelf kiezen kan met HOMEPAGE_FORWARDED_ALLOW_IPS (deploy/docker/app-entrypoint.sh).
"""

import asyncio
import logging
import socket
import time

from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from .dockerstart import own_networks
from .main import app as main_app

log = logging.getLogger("homepage.viaweb")
NAME = "web"
FRESH = 30.0  # zo lang geldt een antwoord
RETRY = 1.0  # een onbekende afzender: hoogstens zo vaak opnieuw opzoeken (de web-container kan net vernieuwd zijn)
LOOKUP = 3.0


class ViaWeb:
    def __init__(self, app, name: str = NAME):
        self.app, self.name = app, name
        self.ips: frozenset[str] = frozenset()
        self.nets: list[str] = []
        self.at = float("-inf")
        self.lock = asyncio.Lock()
        self.trusting = app

    async def _lookup(self) -> frozenset[str] | None:
        """De adressen van de web-container; leeg als de naam niet bestaat, None als de DNS nu geen antwoord gaf."""
        try:
            rows = await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(
                self.name, None, type=socket.SOCK_STREAM), LOOKUP)
        except socket.gaierror as e:
            return frozenset() if e.errno in (socket.EAI_NONAME, getattr(socket, "EAI_NODATA", None)) else None
        except (OSError, TimeoutError):
            return None
        return frozenset(r[4][0] for r in rows)

    async def _refresh(self, peer: str) -> None:
        async with self.lock:
            age = time.monotonic() - self.at
            if age < RETRY or (age < FRESH and peer in self.ips):
                return
            ips = await self._lookup()
            self.at = time.monotonic()
            if ips:
                self.ips, self.nets = ips, []
            elif ips is not None and not self.ips and not self.nets:
                # Nooit gevonden: geen web-container met deze naam.
                self.nets = own_networks()
                log.warning("Geen container met de naam %s: X-Forwarded-For geldt van het hele netwerk (%s). Zet "
                            "HOMEPAGE_FORWARDED_ALLOW_IPS op het adres van je proxy.", self.name, ", ".join(self.nets))
            # Even geen antwoord, of de web-container is net weg: het laatste adres blijft gelden.
            self.trusting = ProxyHeadersMiddleware(self.app, trusted_hosts=[*self.ips, *self.nets])

    async def __call__(self, scope, receive, send):
        # Zonder die koppen valt er niets te geloven (de healthcheck, de worker): dan ook niets opzoeken.
        if scope["type"] not in ("http", "websocket") or not any(
                k.startswith(b"x-forwarded-") for k, _ in scope["headers"]):
            return await self.app(scope, receive, send)
        peer = (scope.get("client") or ("",))[0]
        if peer not in self.ips or time.monotonic() - self.at >= FRESH:
            await self._refresh(peer)
        await self.trusting(scope, receive, send)


app = ViaWeb(main_app)
