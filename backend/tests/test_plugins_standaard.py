"""Nakijkronde 22/12 (E2): de experimentele plugins staan op een nieuwe installatie standaard uit."""
from app import plugins
from app.config import get_settings


def test_experimenteel_standaard_uit(monkeypatch):
    monkeypatch.setattr(get_settings(), "experimental_plugins", False)
    assert plugins.default("wan") is False and plugins.default("cveradar") is False
    assert plugins.default("widgets") is True and plugins.default("overupdates") is True
    monkeypatch.setattr(get_settings(), "experimental_plugins", True)
    assert plugins.default("wan") is True


async def test_nieuwe_installatie_zonder_feeds(authed, monkeypatch):
    monkeypatch.setattr(get_settings(), "experimental_plugins", False)
    lijst = {p["key"]: p["aan"] for p in (await authed.get("/api/plugins")).json()}
    assert not any(lijst[k] for k in plugins.EXPERIMENTAL)
    assert lijst["widgets"] and lijst["overupdates"]
    assert (await authed.get("/api/wan")).status_code == 404
