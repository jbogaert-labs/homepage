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
