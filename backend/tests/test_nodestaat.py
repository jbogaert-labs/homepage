"""Databaseonderzoek DB-17: elke node van een cluster bewaart zijn syslogtoestand en logregels in een eigen rij."""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import async_sessionmaker

from app import logring, nodestaat
from app.db import get_db
from app.i18n import tr
from app.main import app
from app.models import AppState
from app.syslog import server


async def _db():
    agen = app.dependency_overrides[get_db]()
    return agen, await agen.__anext__()


def _row(at: datetime, **extra) -> dict:
    return {"at": at.isoformat(), "started": at.isoformat(), "pid": 1, "received": 1, "stored": 1, "lost": 0,
            "backlog": 0, "down_since": None, "last_error": None, "loss": None, **extra}


async def test_ontvanger_per_node(authed, monkeypatch):
    now = datetime.now(timezone.utc)
    lost = {"since": now.isoformat(), "at": now.isoformat(), "n": 3, "why": server.FULL}
    agen, db = await _db()
    # De gedeelde rij van een vorige versie: haar verlies gaat mee naar de eerste node die schrijft.
    db.add(AppState(key="syslog", value=_row(now, loss=lost)))
    await db.commit()
    assert list(await nodestaat.per_node(db, "syslog")) == [""]
    assert [r["node"] for r in (await authed.get("/api/health")).json()["syslog"]] == [""]
    maker = async_sessionmaker(db.bind, expire_on_commit=False)
    monkeypatch.setenv("HOMEPAGE_NODE_NAME", "hp-a")
    assert await server.Receiver(maker).save_status()
    monkeypatch.setenv("HOMEPAGE_NODE_NAME", "hp-b")
    assert await server.Receiver(maker).save_status()
    await db.rollback()
    assert await db.get(AppState, "syslog", populate_existing=True) is None
    rows = await nodestaat.per_node(db, "syslog")
    assert list(rows) == ["hp-a", "hp-b"] and rows["hp-a"]["loss"]["n"] == 3 and rows["hp-b"]["loss"] is None

    # hp-c viel een uur geleden stil: de andere nodes verbergen dat niet. hp-oud is al lang weg.
    db.add(AppState(key="syslog:hp-c", value=_row(now - timedelta(hours=1))))
    db.add(AppState(key="syslog:hp-oud", value=_row(now - timedelta(days=20))))
    await db.commit()
    items = {i["key"]: i for i in (await authed.get("/api/attention", headers={"X-Taal": "nl"})).json()["items"]}
    assert items["syslog:niet:hp-c"]["title"] == "De syslog-ontvanger op hp-c draait niet"
    assert items["syslog:verlies:hp-a"]["title"] == "3 logregels niet bewaard op hp-a"
    assert not {"syslog", "syslog:verlies", "syslog:niet:hp-a", "syslog:niet:hp-oud"} & set(items)
    assert tr(items["syslog:niet:hp-c"]["title"], "en") == "The syslog receiver on hp-c is not running"
    assert tr(items["syslog:verlies:hp-a"]["title"], "en") == "3 log lines not stored on hp-a"
    assert "Without the receiver" in tr(items["syslog:niet:hp-c"]["text"], "en")
    health = (await authed.get("/api/health")).json()["syslog"]
    assert [(r["node"], r["ok"]) for r in health] == [("hp-a", True), ("hp-b", True), ("hp-c", False)]

    # Vergeten haalt ook zijn rijen weg.
    db.add(AppState(key="logs:worker:hp-c", value={"at": now.isoformat(), "lines": []}))
    await db.commit()
    assert (await authed.delete("/api/health/nodes/hp-c")).status_code == 200
    assert (await authed.delete("/api/health/nodes/hp-c")).status_code == 404
    assert list(await nodestaat.per_node(db, "syslog")) == ["hp-a", "hp-b"]
    assert await nodestaat.per_node(db, "logs:worker") == {}
    await agen.aclose()


async def test_de_laatste_ontvanger_blijft_staan(authed):
    """Eén machine: een ontvanger die al weken stilligt, verdwijnt niet vanzelf uit Aandacht."""
    agen, db = await _db()
    db.add(AppState(key="syslog:hp", value=_row(datetime.now(timezone.utc) - timedelta(days=30))))
    await db.commit()
    await agen.aclose()
    keys = {i["key"] for i in (await authed.get("/api/attention")).json()["items"]}
    assert "syslog" in keys


async def test_logregels_per_node(client, monkeypatch):
    agen, db = await _db()
    db.add(AppState(key="logs:worker", value={"at": "x", "lines": []}))
    await db.commit()
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    monkeypatch.setattr(logring, "_ring", None)
    monkeypatch.setattr(logring, "_flushed", {})
    try:
        logring.install("worker")
        for node in ("hp-a", "hp-b"):
            monkeypatch.setenv("HOMEPAGE_NODE_NAME", node)
            logging.getLogger("homepage.worker").info("regel van %s", node)
            assert await logring.flush(db, "worker")
            await db.commit()
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)
    rows = await nodestaat.per_node(db, "logs:worker")
    assert {n: v["lines"][-1]["msg"] for n, v in rows.items()} == {"hp-a": "regel van hp-a", "hp-b": "regel van hp-b"}
    assert await db.get(AppState, "logs:worker", populate_existing=True) is None
    await agen.aclose()
