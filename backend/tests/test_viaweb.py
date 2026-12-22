"""Docker: the API believes X-Forwarded-For from the web container only."""

import asyncio
import socket

import pytest

from app import dockerstart, viaweb


async def _seen(mw, peer, headers=((b"x-forwarded-for", b"192.168.40.7"), (b"x-forwarded-proto", b"https")),
                kind="http"):
    scope = {"type": kind, "client": (peer, 1234), "scheme": "http" if kind == "http" else "ws",
             "headers": list(headers)}
    await mw(scope, None, None)
    return mw.app.got


class Inner:
    async def __call__(self, scope, receive, send):
        self.got = (scope["client"][0], scope["scheme"])


@pytest.fixture
def dns(monkeypatch):
    state = {"answer": ["172.18.0.6"], "asked": 0}

    async def lookup(self, name, port, **kw):
        state["asked"] += 1
        assert name == "web"
        if isinstance(state["answer"], Exception):
            raise state["answer"]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0)) for ip in state["answer"]]

    monkeypatch.setattr(asyncio.BaseEventLoop, "getaddrinfo", lookup)
    return state


async def test_alleen_de_web_container(dns):
    mw = viaweb.ViaWeb(Inner())
    assert await _seen(mw, "172.18.0.6") == ("192.168.40.7", "https")
    assert await _seen(mw, "172.18.0.6", kind="websocket") == ("192.168.40.7", "wss")
    for other in ("172.18.0.1", "172.18.0.9", "127.0.0.1"):
        assert await _seen(mw, other) == (other, "http")
    # The known address is not looked up again and again.
    assert dns["asked"] == 1


async def test_zonder_koppen_niets_opzoeken(dns):
    mw = viaweb.ViaWeb(Inner())
    assert await _seen(mw, "127.0.0.1", headers=()) == ("127.0.0.1", "http")
    assert dns["asked"] == 0


async def test_nieuw_adres_na_een_update(dns, monkeypatch):
    monkeypatch.setattr(viaweb, "RETRY", 0)
    mw = viaweb.ViaWeb(Inner())
    await _seen(mw, "172.18.0.6")
    dns["answer"] = ["172.18.0.8"]
    assert await _seen(mw, "172.18.0.8") == ("192.168.40.7", "https")
    assert await _seen(mw, "172.18.0.6") == ("172.18.0.6", "http")
    # The DNS does not answer, or the container is gone for a moment: the last address stays.
    for e in (socket.gaierror(socket.EAI_AGAIN, "x"), socket.gaierror(socket.EAI_NONAME, "x")):
        dns["answer"] = e
        await _seen(mw, "172.18.0.5")
        assert await _seen(mw, "172.18.0.8") == ("192.168.40.7", "https")
        assert await _seen(mw, "172.18.0.5") == ("172.18.0.5", "http")


async def test_eigen_compose_zonder_web(dns, monkeypatch):
    """No container with that name (a compose file of your own): the own network, as before."""
    monkeypatch.setattr(viaweb, "RETRY", 0)
    monkeypatch.setattr(viaweb, "own_networks", lambda: ["172.18.0.0/16"])
    mw = viaweb.ViaWeb(Inner())
    dns["answer"] = socket.gaierror(socket.EAI_AGAIN, "x")
    assert await _seen(mw, "172.18.0.5") == ("172.18.0.5", "http")
    dns["answer"] = socket.gaierror(socket.EAI_NONAME, "x")
    assert await _seen(mw, "172.18.0.5") == ("192.168.40.7", "https")
    assert await _seen(mw, "10.0.0.5") == ("10.0.0.5", "http")
    # Once it exists, only that one.
    dns["answer"] = ["172.18.0.6"]
    assert await _seen(mw, "172.18.0.6") == ("192.168.40.7", "https")
    assert await _seen(mw, "172.18.0.5") == ("172.18.0.5", "http")


def test_eigen_netwerk_zonder_route(tmp_path, monkeypatch):
    monkeypatch.setattr(dockerstart, "ROUTE", tmp_path / "weg")
    assert dockerstart.own_networks() == ["127.0.0.1"]
