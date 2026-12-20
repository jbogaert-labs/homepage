"""Uitgaande verzoeken naar een adres dat een gebruiker opgaf (security review 20/12, HP-05).

Een achtergrond, logo, cssthema-thema, ICS-agenda, SearXNG-zoekopdracht of webhook mag nooit bij de container zelf
(loopback) of bij link-local (o.a. cloud-metadata op 169.254.169.254) uitkomen. Naar de schrijfwijze van het adres
kijken volstaat niet: 127.1, 2130706433 en 0x7f.0.0.1 zijn voor de resolver allemaal 127.0.0.1, en een DNS-naam kan
naar eender wat wijzen, ook pas bij de tweede keer opzoeken (DNS-rebinding).

checked_transport() lost daarom elke naam één keer op, controleert ELK adres dat terugkomt, en verbindt met precies
dat gecontroleerde adres. Dat gebeurt per verbinding, dus ook voor elke stap van een doorverwijzing. De naam blijft in
de Host-header en in TLS (SNI en de certificaatcontrole): alleen het opzoeken gebeurt hier. Het LAN mag wel: daar
staan de afbeeldingen, agenda's en thema's meestal.
"""

import asyncio
import ipaddress
import socket

import httpcore
import httpx


class BlockedAddress(httpx.ConnectError):
    """Het adres wijst naar de container zelf of naar link-local. Een httpx.HTTPError, zodat wie al op fouten van
    httpx let, ook deze opvangt."""


def forbidden_ip(text: str) -> bool:
    try:
        ip = ipaddress.ip_address(text.strip("[]").split("%")[0])
    except ValueError:
        return True  # geen adres: niet verbinden
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast


async def checked_address(host: str, port: int) -> str:
    """Het adres om mee te verbinden: elk antwoord van de resolver moet mogen, anders BlockedAddress."""
    host = host.strip("[]")
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as e:
        raise httpx.ConnectError(f"{host}: naam onbekend ({e})") from None
    addrs = [str(i[4][0]) for i in infos]
    if not addrs or any(forbidden_ip(a) for a in addrs):
        raise BlockedAddress(f"{host} wijst naar de container zelf of naar link-local")
    return addrs[0].split("%")[0]


class _CheckedBackend(httpcore.AsyncNetworkBackend):
    def __init__(self) -> None:
        self._inner = httpcore.AnyIOBackend()

    async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        try:
            ip = await checked_address(host, port)
        except httpx.ConnectError as e:
            # httpcore verwacht zijn eigen fouten; httpx maakt er weer een ConnectError van, met deze tekst.
            raise httpcore.ConnectError(str(e)) from None
        return await self._inner.connect_tcp(ip, port, timeout=timeout, local_address=local_address,
                                             socket_options=socket_options)

    async def connect_unix_socket(self, path, timeout=None, socket_options=None):  # pragma: no cover
        raise httpcore.ConnectError("geen unix-sockets")

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


def checked_transport(verify: bool = True) -> httpx.AsyncHTTPTransport:
    """Een httpx-transport dat alleen naar gecontroleerde adressen verbindt (zie boven). Geen proxy uit de omgeving:
    dan zou de controle het adres van de proxy zien in plaats van dat van de bestemming."""
    transport = httpx.AsyncHTTPTransport(verify=verify, trust_env=False)
    # httpx geeft geen eigen netwerk-backend door; tests/test_uitgaand.py bewaakt dat dit attribuut blijft bestaan.
    transport._pool._network_backend = _CheckedBackend()
    return transport


def blocked_message(e: Exception) -> bool:
    """Was deze fout van httpx een geweigerd adres (ook via een doorverwijzing)?"""
    return "wijst naar de container zelf of naar link-local" in str(e)
