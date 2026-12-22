"""Security review (HP-08): the webhook address and SNMP community of a check, and addresses with a key in a tile's
settings (?apikey= in calendar feeds), are stored in the encrypted secrets field. They never come back readable from
the API, revisions or the database columns, and checks, webhooks and integrations keep using the real values."""

import json

from sqlalchemy import select, text

from app import inlinesecrets
from app.integrations import build
from app.models import ApiConnection, Revision, Service
from app.monitoring import checkhooks, checks
from app.security import decrypt_json, encrypt_json

from .test_beveiliging import _db
from .test_integrations import _group

HOOK = "https://discord.example/api/webhooks/123/geheim-token-abc"
FEEDS = "Sonarr = https://sonarr.example/feed/calendar/Sonarr.ics?apikey=s3cr3t-sonarr\nGewoon = https://x.example/a.ics"
ICS = {"url": "https://agenda.example/cal.ics?token=t0k3n-ics", "feeds": FEEDS, "days": 14}


async def _create(authed, **extra):
    g = await _group(authed)
    body = {"group_id": g, "name": "Agenda", "url": "https://agenda.example", "type": "ics", "config": ICS,
            "check": {"type": "snmp", "target": "192.0.2.5", "community": "c0mmunity", "webhook": HOOK}, **extra}
    r = await authed.post("/api/services", json=body)
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def _row(sid: int) -> Service:
    agen, db = await _db()
    try:
        return await db.get(Service, sid)
    finally:
        await agen.aclose()


async def _raw(sid: int) -> str:
    """The plain columns as the database stores them (what a backup contains)."""
    agen, db = await _db()
    try:
        row = (await db.execute(text('SELECT "check", config FROM services WHERE id = :i'), {"i": sid})).one()
        return json.dumps([row[0], row[1]]) if not isinstance(row[0], str) else row[0] + row[1]
    finally:
        await agen.aclose()


async def test_geheimen_staan_versleuteld_en_nooit_leesbaar(authed):
    sid = await _create(authed)
    raw = await _raw(sid)
    for secret in ("geheim-token-abc", "c0mmunity", "s3cr3t-sonarr", "t0k3n-ics"):
        assert secret not in raw
    s = await _row(sid)
    stored = decrypt_json(s.secrets)
    assert stored[inlinesecrets.WEBHOOK] == HOOK and stored[inlinesecrets.COMMUNITY] == "c0mmunity"
    assert stored["config.feeds"] == FEEDS and stored["config.url"] == ICS["url"]
    assert s.config["url"] == "https://agenda.example/cal.ics?token=***"
    out = (await authed.get(f"/api/services/{sid}")).json()
    assert out["check"]["webhook"] == "https://discord.example/***" and out["check"]["community"] == "***"
    assert "apikey=***" in out["config"]["feeds"] and "https://x.example/a.ics" in out["config"]["feeds"]
    assert out["secret_keys"] == []
    layout = json.dumps((await authed.get("/api/layout")).json())
    assert "s3cr3t" not in layout and "geheim-token" not in layout and "c0mmunity" not in layout
    # Revisions store the same (encrypted) form.
    agen, db = await _db()
    snap = json.dumps((await db.execute(select(Revision.snapshot).order_by(Revision.id.desc()))).scalars().first())
    await agen.aclose()
    assert "s3cr3t" not in snap and "geheim-token" not in snap and "c0mmunity" not in snap


async def test_echte_waarden_voor_check_webhook_en_integratie(authed):
    sid = await _create(authed)
    s = await _row(sid)
    assert checkhooks._hook(s) == HOOK
    agen, db = await _db()
    maker = lambda: _Ctx(db)
    check = await checks._with_community(maker, sid, s.check)
    await agen.aclose()
    assert check["community"] == "c0mmunity"
    integ = build(s, {False: None, True: None})
    assert integ.config["feeds"] == FEEDS and integ.config["url"] == ICS["url"]
    assert not any(inlinesecrets.reserved(k) for k in integ.secrets)


class _Ctx:
    def __init__(self, db):
        self.db = db

    async def __aenter__(self):
        return self.db

    async def __aexit__(self, *a):
        return False


async def test_formulier_houdt_wist_en_vervangt(authed):
    sid = await _create(authed)
    form = (await authed.get(f"/api/services/{sid}")).json()
    body = {k: form[k] for k in ("group_id", "name", "url", "type", "check", "config")}
    # Unchanged (masked values come back as they were shown): the stored secrets stay.
    assert (await authed.patch(f"/api/services/{sid}", json=body)).status_code == 200
    stored = decrypt_json((await _row(sid)).secrets)
    assert stored[inlinesecrets.WEBHOOK] == HOOK and stored["config.feeds"] == FEEDS
    # A feed line added next to the masked one keeps the old key and stores the new one.
    body["config"] = {**body["config"], "feeds": body["config"]["feeds"] + "\nRadarr = https://r.example/c.ics?apikey=r4d4rr"}
    assert (await authed.patch(f"/api/services/{sid}", json=body)).status_code == 200
    s = await _row(sid)
    assert decrypt_json(s.secrets)["config.feeds"] == FEEDS + "\nRadarr = https://r.example/c.ics?apikey=r4d4rr"
    assert "r4d4rr" not in json.dumps(s.config)
    # Webhook emptied and community changed.
    body["check"] = {**body["check"], "community": "nieuw"}
    body["check"].pop("webhook")
    assert (await authed.patch(f"/api/services/{sid}", json=body)).status_code == 200
    stored = decrypt_json((await _row(sid)).secrets)
    assert inlinesecrets.WEBHOOK not in stored and stored[inlinesecrets.COMMUNITY] == "nieuw"
    # A masked key that belongs to no stored address must be typed again.
    body["config"] = {**body["config"], "url": "https://ander.example/cal.ics?token=***"}
    r = await authed.patch(f"/api/services/{sid}", json=body)
    assert r.status_code == 422 and "opnieuw" in r.text


async def test_proef_met_gemaskeerde_community_en_webhook(authed, monkeypatch):
    sid = await _create(authed)
    seen = {}

    async def fake_run(check, url, clients=None, routes=None):
        seen["community"] = check.get("community")
        return checks.Outcome(True)
    monkeypatch.setattr(checks, "run_check", fake_run)
    r = await authed.post("/api/checks/proef", json={"check": {"type": "snmp", "target": "192.0.2.5",
                                                               "community": "***"}, "service_id": sid})
    assert r.status_code == 200, r.text
    assert seen["community"] == "c0mmunity"
    r = await authed.post("/api/checks/proef", json={"check": {"type": "snmp", "target": "192.0.2.5",
                                                               "community": "***"}})
    assert r.status_code == 422

    async def fake_send(client, url, body):
        seen["url"] = url
    monkeypatch.setattr(checkhooks, "send", fake_send)
    r = await authed.post("/api/checks/webhook-proef", json={"webhook": "https://discord.example/***",
                                                             "service_id": sid})
    assert r.status_code == 200 and seen["url"] == HOOK


async def test_andere_code_die_check_vervangt_houdt_de_webhook(authed):
    sid = await _create(authed)
    agen, db = await _db()
    s = await db.get(Service, sid)
    s.check = {**s.check, "paused": True}
    await db.commit()
    s = await db.get(Service, sid)
    assert decrypt_json(s.secrets)[inlinesecrets.WEBHOOK] == HOOK
    # Another check type: the community no longer belongs to it.
    s.check = {"type": "ping", "target": "192.0.2.5"}
    await db.commit()
    assert inlinesecrets.COMMUNITY not in decrypt_json((await db.get(Service, sid)).secrets)
    await agen.aclose()


async def test_migratie_zet_oude_rijen_en_revisies_om(authed):
    """Rows written before this version (bypassing the ORM, like the old code did) are converted by migration 0047."""
    import importlib
    import sys
    from unittest import mock

    g = await _group(authed)
    agen, db = await _db()
    legacy = {"check": {"type": "http", "target": "https://x.example", "webhook": HOOK},
              "config": {"feeds": FEEDS}, "secrets": encrypt_json({"token": "eigen"})}
    sid = (await db.execute(Service.__table__.insert().values(group_id=g, name="Oud", type="ics", position=9,
                                                              tags=[], **legacy).returning(Service.id))).scalar_one()
    aid = (await db.execute(ApiConnection.__table__.insert().values(
        name="A", category="x", kind="ics", url="https://a.example", config={"feeds": FEEDS},
        secrets=None).returning(ApiConnection.id))).scalar_one()
    rid = (await db.execute(Revision.__table__.insert().values(summary="oud", snapshot={"pages": [{"groups": [{
        "services": [{"id": sid, **legacy}]}]}]}).returning(Revision.id))).scalar_one()
    await db.commit()
    # Old rows still work before the migration: the webhook is read from the check.
    assert checkhooks._hook(await db.get(Service, sid)) == HOOK

    sys.path.insert(0, "alembic/versions")
    try:
        mig = importlib.import_module("0047_geheimen_uit_check_en_config")
    finally:
        sys.path.pop(0)

    def run(conn):
        with mock.patch.object(mig.op, "get_bind", return_value=conn):
            mig.upgrade()
    await (await db.connection()).run_sync(run)
    await db.commit()
    db.expire_all()
    s = await db.get(Service, sid)
    assert "webhook" not in s.check and "s3cr3t" not in json.dumps(s.config)
    assert decrypt_json(s.secrets) == {"token": "eigen", inlinesecrets.WEBHOOK: HOOK, "config.feeds": FEEDS}
    a = await db.get(ApiConnection, aid)
    assert decrypt_json(a.secrets) == {"config.feeds": FEEDS} and "s3cr3t" not in json.dumps(a.config)
    snap = json.dumps((await db.get(Revision, rid)).snapshot)
    assert "s3cr3t" not in snap and "geheim-token" not in snap
    await agen.aclose()


async def test_webhookfout_toont_het_adres_niet(monkeypatch):
    import httpx

    async def niet_geblokkeerd(url):
        return None

    def kapot(request):
        raise httpx.ConnectError(f"cannot connect to {request.url}")

    monkeypatch.setattr(checkhooks, "_blocked", niet_geblokkeerd)
    async with httpx.AsyncClient(transport=httpx.MockTransport(kapot)) as c:
        error = await checkhooks.send(c, HOOK, {"a": 1})
    assert error.startswith("ConnectError") and "geheim-token-abc" not in error
    assert "https://discord.example/***" in error
