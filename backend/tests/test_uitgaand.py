"""Security review 20/12 (HP-05): outbound requests to an address a user typed never reach the container itself or a
link-local address, whatever the notation, whatever a DNS name resolves to, and also not through a redirect. The
check happens on the address the connection really uses, so a name that changes its answer (DNS rebinding) cannot
slip through between a check and the connection."""

import asyncio
import socket

import httpx
import pytest

from app import uitgaand
from app.monitoring import checkhooks
from app.routers import weergave


@pytest.mark.parametrize("host", ["127.0.0.1", "127.1", "2130706433", "0x7f.0.0.1", "017700000001", "localhost",
                                  "::1", "::ffff:127.0.0.1", "0.0.0.0", "169.254.169.254", "fe80::1"])
async def test_alle_schrijfwijzen_van_loopback_en_link_local(host):
    with pytest.raises(uitgaand.BlockedAddress):
        await uitgaand.checked_address(host, 80)


async def test_lan_en_internet_mogen():
    assert await uitgaand.checked_address("192.168.40.20", 443) == "192.168.40.20"
    assert await uitgaand.checked_address("10.1.2.3", 80) == "10.1.2.3"


def _resolver(monkeypatch, answers: dict[str, list[str]]):
    """Fake DNS: each lookup of a name returns the next answer from its list (the last one repeats)."""
    asked: list[str] = []
    real = asyncio.get_running_loop().getaddrinfo

    async def fake(host, port, *a, **kw):
        if host not in answers:
            return await real(host, port, *a, **kw)
        asked.append(host)
        ips = answers[host]
        ip = ips.pop(0) if len(ips) > 1 else ips[0]
        fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
        return [(fam, socket.SOCK_STREAM, 6, "", (ip, port))]
    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", fake)
    return asked


async def test_naam_naar_metadata_of_loopback(monkeypatch):
    _resolver(monkeypatch, {"metadata.example": ["169.254.169.254"], "eigen.example": ["127.0.0.1"]})
    for host in ("metadata.example", "eigen.example"):
        with pytest.raises(uitgaand.BlockedAddress):
            await uitgaand.checked_address(host, 80)


async def test_transport_verbindt_met_het_gecontroleerde_adres(monkeypatch):
    """A local listener on loopback stands in for 'the container itself'. Every way to reach it is refused, and
    nothing ever connects to it."""
    hits = []

    async def handle(reader, writer):
        hits.append(1)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
        await writer.drain()
        writer.close()
    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    # rebind.example: first a LAN address (what a separate check would see), then loopback (what httpx would use).
    _resolver(monkeypatch, {"rebind.example": ["192.168.40.20", "127.0.0.1"], "eigen.example": ["127.0.0.1"]})
    await uitgaand.checked_address("rebind.example", port)  # the first answer passes
    try:
        async with httpx.AsyncClient(transport=uitgaand.checked_transport(), timeout=5) as c:
            for url in (f"http://127.1:{port}/", f"http://2130706433:{port}/", f"http://eigen.example:{port}/",
                        f"http://rebind.example:{port}/"):
                with pytest.raises(httpx.ConnectError) as e:
                    await c.get(url)
                assert uitgaand.blocked_message(e.value), (url, e.value)
    finally:
        server.close()
        await server.wait_closed()
    assert hits == []
    # Without the checked transport the same request does arrive (so the test really exercises the listener).
    async with httpx.AsyncClient(timeout=5) as c:
        server = await asyncio.start_server(handle, "127.0.0.1", port)
        try:
            assert (await c.get(f"http://127.0.0.1:{port}/")).text == "ok"
        finally:
            server.close()
            await server.wait_closed()
    assert hits == [1]


def test_httpx_heeft_nog_een_netwerk_backend():
    """checked_transport sets httpcore's private _network_backend: an httpx/httpcore upgrade that renames it must fail
    here instead of silently dropping the check."""
    t = uitgaand.checked_transport()
    assert isinstance(t._pool._network_backend, uitgaand._CheckedBackend)


async def test_achtergrond_via_naam_naar_loopback(authed, monkeypatch):
    _resolver(monkeypatch, {"bg.example": ["127.0.0.1"]})
    for url in ("http://bg.example/x.png", "http://127.1/x.png", "http://2130706433/x.png"):
        r = await authed.post("/api/achtergrond/url", json={"url": url})
        assert r.status_code == 400 and "link-local" in r.json()["detail"], (url, r.text)
    assert weergave.fetch_failed(httpx.ConnectError("x")).status_code == 502


async def test_webhook_client_controleert_bij_het_verbinden(monkeypatch):
    # The pre-check (_blocked) sees a public address, the connection would see loopback.
    asked = _resolver(monkeypatch, {"hooks.example": ["192.0.2.10", "127.0.0.1"]})
    async with checkhooks.hook_client() as client:
        error = await checkhooks.send(client, "http://hooks.example/x", {"a": 1})
    assert asked == ["hooks.example", "hooks.example"]
    assert error and "link-local" in error


@pytest.mark.parametrize("host", ["64:ff9b::7f00:1", "64:ff9b::a9fe:a9fe", "64:ff9b:1::7f00:1", "2002:7f00:1::1",
                                  "2002:a9fe:a9fe::1", "::127.0.0.1", "0.1.2.3", "2001:0:4136:e378:8000:63bf:80ff:fffe"])
async def test_ingepakte_ipv4_adressen_en_dit_netwerk(host):
    """NAT64, 6to4, Teredo and the old IPv4-compatible form carry an IPv4 address that ends up being used; 0.x.x.x
    reaches the machine itself on Linux. (The Teredo address embeds 127.0.0.1 as its obfuscated client address.)"""
    with pytest.raises(uitgaand.BlockedAddress):
        await uitgaand.checked_address(host, 80)


def test_gewone_ipv6_en_nat64_naar_het_lan_mogen():
    assert not uitgaand.forbidden_ip("2001:db8::1")
    assert not uitgaand.forbidden_ip("64:ff9b::c000:20a")  # 192.0.2.10 via NAT64
    assert not uitgaand.forbidden_ip("2002:c000:20a::1")


async def test_volgend_adres_als_het_eerste_niet_lukt(monkeypatch):
    """A name with two checked addresses: the first refuses the connection, the second answers."""
    async def handle(reader, writer):
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
        await writer.drain()
        writer.close()
    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    tried = []

    async def addrs(host, p):
        return ["192.0.2.1", "192.0.2.2"]

    class Inner:
        async def connect_tcp(self, ip, p, **kw):
            tried.append(ip)
            if ip == "192.0.2.1":
                import httpcore
                raise httpcore.ConnectError("refused")
            return await uitgaand.httpcore.AnyIOBackend().connect_tcp("127.0.0.1", port, **kw)
    monkeypatch.setattr(uitgaand, "checked_addresses", addrs)
    t = uitgaand.checked_transport()
    t._pool._network_backend._inner = Inner()
    try:
        async with httpx.AsyncClient(transport=t, timeout=5) as c:
            assert (await c.get(f"http://twee.example:{port}/")).text == "ok"
    finally:
        server.close()
        await server.wait_closed()
    assert tried == ["192.0.2.1", "192.0.2.2"]
