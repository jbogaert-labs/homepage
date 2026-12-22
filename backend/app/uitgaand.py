"""Uitgaande verzoeken naar een adres dat een gebruiker opgaf (security review 20/12, HP-05).

Een achtergrond, logo, cssthema-thema, ICS-agenda, SearXNG-zoekopdracht of webhook mag nooit bij de container zelf
(loopback) of bij link-local (o.a. cloud-metadata op 169.254.169.254) uitkomen. Naar de schrijfwijze van het adres
kijken volstaat niet: 127.1, 2130706433 en 0x7f.0.0.1 zijn voor de resolver allemaal 127.0.0.1, en een DNS-naam kan
naar eender wat wijzen, ook pas bij de tweede keer opzoeken (DNS-rebinding).

checked_transport() lost daarom elke naam één keer op, controleert ELK adres dat terugkomt, en verbindt met precies
een gecontroleerd adres: lukt het eerste niet (bv. IPv6 zonder route), dan het volgende. Dat gebeurt per verbinding, dus ook voor elke stap van een doorverwijzing. De naam blijft in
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


# Adressen waarin een IPv4-adres zit dat de router of de kernel weer uitpakt: NAT64 (RFC 6052 en de lokale prefix van
# RFC 8215, met het IPv4-adres in de laatste 32 bits), 6to4 (2002::/16) en de oude IPv4-compatibele vorm (::/96).
# 64:ff9b::7f00:1 komt via een NAT64-gateway uit bij 127.0.0.1 van die gateway; ook dat weigeren we.
NAT64 = (ipaddress.ip_network("64:ff9b::/96"), ipaddress.ip_network("64:ff9b:1::/48"))
IPV4_COMPAT = ipaddress.ip_network("::/96")
THIS_NET = ipaddress.ip_network("0.0.0.0/8")  # 0.x.x.x: Linux verbindt dan met de eigen machine


def _embedded(ip: ipaddress.IPv6Address) -> ipaddress.IPv4Address | None:
    if ip.ipv4_mapped:
        return ip.ipv4_mapped
    if ip.sixtofour:
        return ip.sixtofour
    if ip.teredo:
        return ip.teredo[1]
    if any(ip in net for net in NAT64) or (ip in IPV4_COMPAT and int(ip) > 1):
        return ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    return None


def forbidden_ip(text: str) -> bool:
    try:
        ip = ipaddress.ip_address(text.strip("[]").split("%")[0])
    except ValueError:
        return True  # geen adres: niet verbinden
    if isinstance(ip, ipaddress.IPv6Address) and (inner := _embedded(ip)) is not None and _bad(inner):
        return True
    return _bad(ip)


def _bad(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast
            or (isinstance(ip, ipaddress.IPv4Address) and ip in THIS_NET))


async def checked_addresses(host: str, port: int) -> list[str]:
    """De adressen om mee te verbinden, in de volgorde van de resolver en zonder dubbels: elk antwoord van de resolver
    moet mogen, anders BlockedAddress (één verkeerd antwoord maakt de hele naam verdacht)."""
    host = host.strip("[]")
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as e:
        raise httpx.ConnectError(f"{host}: naam onbekend ({e})") from None
    addrs = [str(i[4][0]) for i in infos]
    if not addrs or any(forbidden_ip(a) for a in addrs):
        raise BlockedAddress(f"{host} wijst naar de container zelf of naar link-local")
    return list(dict.fromkeys(a.split("%")[0] for a in addrs))


async def checked_address(host: str, port: int) -> str:
    """Het eerste gecontroleerde adres (zie checked_addresses)."""
    return (await checked_addresses(host, port))[0]


class _CheckedBackend(httpcore.AsyncNetworkBackend):
    def __init__(self) -> None:
        self._inner = httpcore.AnyIOBackend()

    async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        try:
            ips = await checked_addresses(host, port)
        except httpx.ConnectError as e:
            # httpcore verwacht zijn eigen fouten; httpx maakt er weer een ConnectError van, met deze tekst.
            raise httpcore.ConnectError(str(e)) from None
        # Alleen gecontroleerde adressen, na elkaar: zoals een browser het volgende probeert als het eerste niet lukt.
        for n, ip in enumerate(ips):
            try:
                return await self._inner.connect_tcp(ip, port, timeout=timeout, local_address=local_address,
                                                     socket_options=socket_options)
            except (httpcore.ConnectError, httpcore.ConnectTimeout):
                if n == len(ips) - 1:
                    raise
        raise httpcore.ConnectError(f"{host}: geen adres")  # pragma: no cover - checked_addresses geeft er altijd één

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
