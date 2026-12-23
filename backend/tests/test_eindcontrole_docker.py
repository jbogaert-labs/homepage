"""Eindcontrole als nieuwe gebruiker (23/12): een verse Docker-installatie en een update van 0.12.0, in twee talen."""

from datetime import datetime, timedelta, timezone

import pytest
from app import i18n, nodesleutel, outside, setupcheck
from app.config import get_settings
from app.health import security
from app.models import AppState

from .test_buitenaf import _db

GATEWAY = "172.18.0.1"


@pytest.fixture
def docker(monkeypatch):
    monkeypatch.setattr(get_settings(), "beheerd_door", "docker")


# --- vertaling: een naam met een tekst erachter ------------------------------------------------------------------

def test_naam_met_fout_wordt_vertaald():
    assert i18n.tr("Plex: Geheim ontbreekt: api_key", "en") == "Plex: Secret missing: api_key"
    assert i18n.tr("Proxmox-tegel pve: Geheim ontbreekt: username", "en") == "Proxmox tile pve: Secret missing: username"


def test_los_woord_na_een_naam_blijft_staan():
    assert i18n.tr("Kelder: Opslag", "en") == "Kelder: Opslag"


@pytest.mark.parametrize("nodes", [
    {"a": {"code": "1"}, "b": {"code": "2"}},
    {"a": {"key": "1"}, "b": {"key": "2"}},
    {"a": {"skew": 90.0}},
])
def test_meldingen_over_nodes_zijn_helemaal_vertaald(nodes):
    now = datetime.now(timezone.utc)
    nodes = {h: {**v, "at": now.isoformat()} for h, v in nodes.items()}
    texts = (nodesleutel.problems(nodes, now, {}) + nodesleutel.versie_problemen(nodes, now)
             + nodesleutel.klok_problemen(nodes, now))
    assert texts
    for t in texts:
        en = i18n.tr(t, "en")
        assert en != t and " node" in en and " de " not in en


# --- update van 0.12.0: de container-id van vroeger is geen node ---------------------------------------------------

async def _nodes(db, monkeypatch, naam):
    now = datetime.now(timezone.utc)
    monkeypatch.setattr(nodesleutel, "node_name", lambda: naam)
    db.add(AppState(key=nodesleutel.KEY, value={
        "aa074b094ea8": {"code": "oud", "at": (now - timedelta(minutes=3)).isoformat()},
        "pve-node2": {"code": "x", "at": now.isoformat()}}))
    await db.flush()
    return await nodesleutel.report(db, now)


async def test_oude_container_telt_niet_meer_mee(authed, monkeypatch, docker):
    agen, db = await _db()
    try:
        assert set(await _nodes(db, monkeypatch, "docker")) == {"docker", "pve-node2"}
    finally:
        await agen.aclose()


async def test_zonder_vaste_naam_of_buiten_docker_blijven_de_nodes(authed, monkeypatch):
    agen, db = await _db()
    try:
        assert "aa074b094ea8" in await _nodes(db, monkeypatch, "docker")
    finally:
        await agen.aclose()


# --- het gateway-adres van Docker is geen bezoek van buitenaf -------------------------------------------------------

async def test_gateway_geeft_geen_waarschuwing_over_het_slot(authed, monkeypatch):
    agen, db = await _db()
    try:
        monkeypatch.setattr(outside, "docker_gateway", lambda: GATEWAY)
        db.add(AppState(key=outside.SEEN_KEY, value={"last": {"ip": GATEWAY, "access": None}}))
        await db.flush()
        assert (await security.check_access(db))["level"] == "info"
        (await db.get(AppState, outside.SEEN_KEY)).value = {"last": {"ip": "203.0.113.9", "access": None}}
        await db.flush()
        assert (await security.check_access(db))["level"] == "warn"
    finally:
        await agen.aclose()


async def test_gateway_wordt_niet_als_bezoek_bewaard(authed, monkeypatch):
    async def where(*a, **k):
        return {"outside": True, "via_cf": False, "ip": GATEWAY, "why": outside.GATEWAY_WHY}

    monkeypatch.setattr(outside, "where", where)
    r = (await authed.get("/api/outside", headers={"X-Taal": "nl"})).json()
    assert r["outside"] is True and r["seen"] == {}


# --- teksten die in Docker naar Debian verwezen ----------------------------------------------------------------------

@pytest.mark.parametrize(("npm", "state"), [("", "half"), ("192.168.40.5", "ok"), ("geen-adres", "half")])
def test_lan_row_in_docker(monkeypatch, docker, npm, state):
    monkeypatch.setattr(get_settings(), "npm_ip", npm)
    row = setupcheck.lan_row()
    assert row["state"] == state
    assert "install.sh" not in str(row) and "homepage.env" not in str(row)


async def test_setup_code_in_docker(client, docker):
    assert (await client.get("/api/auth/state")).json()["setup_token_pad"] == "docker compose logs api"
