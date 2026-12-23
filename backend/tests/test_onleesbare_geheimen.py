"""Bug audit (H1): a secret that this node cannot decrypt (another secret.key, or a dump restored on a new
installation) must not take the dashboard down. The layout loads and marks the tile, a new value can be typed in, the
integration and SSH scans report a clear error, and signing in with 2FA explains what to do instead of a 500."""

import pyotp
import pytest
from cryptography.fernet import Fernet

from app import security
from app.integrations import IntegrationError, build
from app.models import Service
from app.security import decrypt_json

from .conftest import PASSWORD
from .test_beveiliging import _db
from .test_integrations import _group


@pytest.fixture
def andere_sleutel(monkeypatch):
    def wissel():
        other = Fernet(Fernet.generate_key())
        monkeypatch.setattr(security, "_fernet", lambda: other)
    return wissel


async def _tegel(authed) -> int:
    g = await _group(authed)
    r = await authed.post("/api/services", json={"group_id": g, "name": "NAS", "url": "https://nas.example",
                                                 "type": "link", "secrets": {"password": "oud"}})
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def test_dashboard_laadt_en_tegel_is_te_herstellen(authed, andere_sleutel):
    sid = await _tegel(authed)
    andere_sleutel()
    r = await authed.get("/api/layout")
    assert r.status_code == 200, r.text
    tile = next(s for p in r.json()["pages"] for g in p["groups"] for s in g["services"] if s["id"] == sid)
    assert tile["secrets_unreadable"] is True and tile["secret_keys"] == []
    form = (await authed.get(f"/api/services/{sid}")).json()
    assert form["secrets_unreadable"] is True
    body = {k: form[k] for k in ("group_id", "name", "url", "type", "check", "config")}
    r = await authed.patch(f"/api/services/{sid}", json={**body, "secrets": {"password": "nieuw"}})
    assert r.status_code == 200, r.text
    agen, db = await _db()
    try:
        s = await db.get(Service, sid)
        assert decrypt_json(s.secrets, strict=True) == {"password": "nieuw"}
    finally:
        await agen.aclose()
    assert (await authed.get(f"/api/services/{sid}")).json()["secrets_unreadable"] is False


async def test_integratie_geeft_een_duidelijke_fout(authed, andere_sleutel):
    sid = await _tegel(authed)
    andere_sleutel()
    agen, db = await _db()
    try:
        s = await db.get(Service, sid)
        s.type = "proxmox"
        with pytest.raises(IntegrationError, match="andere secret.key"):
            build(s, None)
    finally:
        await agen.aclose()


async def test_inloggen_met_2fa_legt_uit_wat_te_doen(authed, andere_sleutel):
    code = pyotp.TOTP(authed.totp_secret).now()
    andere_sleutel()
    r = await authed.post("/api/auth/login", json={"username": "alex", "password": PASSWORD, "code": code})
    assert r.status_code == 409
    assert "2fa-reset" in r.json()["detail"]


def test_decrypt_geeft_unreadable(andere_sleutel):
    blob = security.encrypt_json({"a": "b"})
    andere_sleutel()
    assert security.decrypt_json(blob) == {}
    assert security.readable(blob) is False
    with pytest.raises(security.Unreadable):
        security.decrypt_json(blob, strict=True)
    with pytest.raises(ValueError, match="andere secret.key"):
        security.decrypt(blob)


async def test_updates_ronde_meldt_de_host_en_gaat_door():
    from app.models import SshHost
    from app.monitoring import updates

    h = SshHost(id=7, name="pve1", host="192.0.2.7", port=22, host_key="x", updates="host")
    out = await updates.from_ssh(h, security.Unreadable())
    assert len(out) == 1 and "niet te lezen" in out[0]["error"] and "andere secret.key" in out[0]["error"]


# --- hercontrole 23/12 -------------------------------------------------------------------------------------------

async def _secrets(model, id_: int) -> str | None:
    agen, db = await _db()
    try:
        return (await db.get(model, id_)).secrets
    finally:
        await agen.aclose()


def _oud(sess_expired: list):
    """Geen recente 2FA: de bevestiging weigert, zoals na een kwartier."""
    from fastapi import HTTPException

    async def weiger(sess, user):
        sess_expired.append(1)
        raise HTTPException(403, "2FA nodig")
    return weiger


async def test_ander_adres_vraagt_ook_2fa_als_het_geheim_onleesbaar_is(authed, andere_sleutel, monkeypatch):
    from app.models import ApiConnection
    from app.routers import apis, layout

    sid = await _tegel(authed)
    r = await authed.post("/api/apis", json={"name": "Api", "kind": "rest", "url": "https://api.example",
                                             "secrets": {"token": "oud"}})
    aid = r.json()["id"]
    form = (await authed.get(f"/api/services/{sid}")).json()
    body = {k: form[k] for k in ("group_id", "name", "url", "type", "check", "config")}
    tegel, api = await _secrets(Service, sid), await _secrets(ApiConnection, aid)
    asked = []
    monkeypatch.setattr(layout, "recent_auth", _oud(asked))
    monkeypatch.setattr(apis, "recent_auth", _oud(asked))
    andere_sleutel()
    r = await authed.patch(f"/api/services/{sid}", json={**body, "url": "https://ander.example"})
    assert r.status_code == 403, r.text
    r = await authed.patch(f"/api/apis/{aid}", json={"name": "Api", "kind": "rest", "url": "https://ander.example"})
    assert r.status_code == 403, r.text
    assert len(asked) == 2
    # Hetzelfde adres: gewoon te bewaren, en het onleesbare geheim blijft staan (ook als er niets nieuws bij is).
    r = await authed.patch(f"/api/services/{sid}", json={**body, "name": "NAS 2", "secrets": {"password": ""}})
    assert r.status_code == 200, r.text
    r = await authed.patch(f"/api/apis/{aid}", json={"name": "Api 2", "kind": "rest", "url": "https://api.example",
                                                     "secrets": {}})
    assert r.status_code == 200, r.text
    assert (await _secrets(Service, sid), await _secrets(ApiConnection, aid)) == (tegel, api)


async def test_verhuizen_naar_api_beheer_laat_onleesbare_sleutels_staan(authed, andere_sleutel):
    g = await _group(authed)
    r = await authed.post("/api/services", json={"group_id": g, "name": "PVE", "url": "https://pve.example",
                                                 "type": "proxmox", "secrets": {"token": "oud"}})
    sid = r.json()["id"]
    before = await _secrets(Service, sid)
    assert [a["service_id"] for a in (await authed.get("/api/apis/suggest")).json()["adopt"]] == [sid]
    andere_sleutel()
    assert (await authed.get("/api/apis/suggest")).json()["adopt"] == []
    r = await authed.post("/api/apis/adopt", json={"service_ids": [sid]})
    assert r.status_code == 409 and "PVE" in r.json()["detail"] and "secret.key" in r.json()["detail"]
    assert await _secrets(Service, sid) == before
    assert (await authed.get("/api/apis")).json()["apis"] == []


async def test_webhooks_en_push_adres_zonder_serverfout(authed, andere_sleutel):
    sid = await _tegel(authed)
    hook = (await authed.post("/api/webhooks", json={"name": "PVE", "kind": "proxmox"})).json()
    push = (await authed.post(f"/api/services/{sid}/push")).json()
    assert push["path"] and push["unreadable"] is False
    andere_sleutel()
    r = await authed.get("/api/webhooks")
    assert r.status_code == 200 and [w["token"] for w in r.json()] == [None]
    r = await authed.get(f"/api/services/{sid}/push")
    assert r.status_code == 200 and r.json()["path"] is None and r.json()["unreadable"] is True
    # Wat al in gebruik is, werkt nog; en een nieuw adres maken kan.
    assert (await authed.post(f"/api/hooks/{hook['token']}", json={"title": "x"})).status_code == 202
    r = await authed.post(f"/api/services/{sid}/push/rotate")
    assert r.status_code == 200 and r.json()["path"] and r.json()["unreadable"] is False


async def test_configversies_leggen_uit_wat_er_is_en_de_kopie_gaat_door(authed, andere_sleutel):
    from datetime import datetime, timedelta, timezone

    from app.monitoring import configs

    now = datetime.now(timezone.utc)
    agen, db = await _db()
    try:
        await configs.store(db, "x:1", "Router", "file", "een\n", now - timedelta(days=2))
        v, _ = await configs.store(db, "x:1", "Router", "file", "een\ntwee\n", now - timedelta(days=1))
        await db.commit()
        vid = v.id
        andere_sleutel()
        r = await authed.get(f"/api/configs/versions/{vid}/diff")
        assert r.status_code == 409 and "secret.key" in r.json()["detail"]
        assert (await authed.get("/api/search", params={"q": "twee"})).status_code == 200
        v, first = await configs.store(db, "x:1", "Router", "file", "een\ntwee\ndrie\n", now)
        await db.commit()
        assert v is not None and not first and v.added == 3
    finally:
        await agen.aclose()


async def test_manuele_update_legt_uit_en_meldt(authed, andere_sleutel):
    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from app.db import get_db
    from app.main import app
    from app.models import Notification, SshHost, UpdateRun
    from app.monitoring import upgrade
    from app.security import encrypt

    agen = app.dependency_overrides[get_db]()
    db = await agen.__anext__()
    try:
        h = SshHost(name="pve1", host="192.0.2.7", port=22, username="root", host_key="x", password=encrypt("oud"))
        db.add(h)
        await db.flush()
        r = UpdateRun(target=f"ssh:{h.id}", target_name="pve1", trigger="manueel", security_only=False, status="wacht",
                      reboot_needed=False)
        db.add(r)
        await db.commit()
        rid = r.id

        andere_sleutel()
        maker = async_sessionmaker(db.bind, expire_on_commit=False)
        await upgrade.run_batch(maker, None, [rid])
        await db.refresh(r)
        assert r.status == "fout" and "pve1 is onleesbaar" in r.error and "secret.key" in r.error
        notes = (await db.execute(select(Notification))).scalars().all()
        assert any("pve1" in n.title and "secret.key" in (n.body or "") for n in notes)
    finally:
        await agen.aclose()


async def test_ssh_sleutel_controle_gaat_door_voor_de_andere_hosts(authed, andere_sleutel):
    from app import ssh_pin
    from app.models import SshHost
    from app.security import encrypt

    agen, db = await _db()
    try:
        oud = encrypt("oud")
        andere_sleutel()
        a = SshHost(name="a", host="192.0.2.7", port=22, username="root", password=oud)
        b = SshHost(name="b", host="192.0.2.8", port=22, username="root", password=encrypt("nieuw"))
        db.add_all([a, b])
        await db.commit()

        async def fn(h, login):
            return {"state": "ok", "text": login.password}
        out = await ssh_pin.run_all(db, [a, b], fn)
        assert out[a.id]["state"] == "fout" and "secret.key" in out[a.id]["text"]
        assert out[b.id] == {"state": "ok", "text": "nieuw"}
    finally:
        await agen.aclose()
