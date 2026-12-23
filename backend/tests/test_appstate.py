"""Databaseonderzoek DB-15: het overzicht las tientallen sleutels uit app_state met elk een eigen vraag."""
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app import appstate, attention
from app.db import get_db
from app.main import app
from app.models import AppState
from app.routers import overzicht


async def _db():
    agen = app.dependency_overrides[get_db]()
    return agen, await agen.__anext__()


async def test_vooraf_gelezen_en_wat_ontbreekt(authed):
    agen, db = await _db()
    db.add(AppState(key="een", value={"a": 1}))
    db.add(AppState(key="soort:1", value={"b": 2}))
    db.add(AppState(key="soortx1", value={}))
    await db.commit()
    await agen.aclose()
    agen, db = await _db()
    seen = []

    def count(conn, cur, stmt, params, ctx, many):
        seen.append(params)
    await appstate.preload(db, ["een", "weg"], ("soort:",))
    event.listen(Engine, "before_cursor_execute", count)
    try:
        assert await appstate.value(db, "een") == {"a": 1} and await appstate.value(db, "soort:1") == {"b": 2}
        assert await appstate.value(db, "weg") == {} and (await db.get(AppState, "een")).value == {"a": 1}
        assert seen == []
        assert await appstate.value(db, "soortx1") == {} and len(seen) == 1
        # Opnieuw vooraf lezen ziet wat een ander intussen schreef.
        agen2, db2 = await _db()
        (await db2.get(AppState, "een")).value = {"a": 9}
        db2.add(AppState(key="weg", value={"c": 3}))
        await db.commit()
        await db2.commit()
        await agen2.aclose()
        await appstate.preload(db, ["een", "weg"])
        assert await appstate.value(db, "een") == {"a": 9} and await appstate.value(db, "weg") == {"c": 3}
        # Losgelaten: weer gewoon uit de database.
        appstate.release(db)
        seen.clear()
        assert await appstate.value(db, "een") == {"a": 9} and len(seen) == 1
    finally:
        event.remove(Engine, "before_cursor_execute", count)
        await agen.aclose()


async def test_overzicht_met_weinig_vragen(authed, monkeypatch):
    agen, db = await _db()
    for k in attention.PRELOAD | set(overzicht._VOORAF):
        if await db.get(AppState, k) is None:
            db.add(AppState(key=k, value={}))
    await db.commit()
    await agen.aclose()
    await authed.get("/api/overzicht")
    seen: list[str] = []

    def count(conn, cur, stmt, params, ctx, many):
        if "FROM app_state" in stmt:
            seen.append(str(params))

    async def ask():
        seen.clear()
        event.listen(Engine, "before_cursor_execute", count)
        try:
            r = (await authed.get("/api/overzicht?delen=status,zabbix,updates,net,cron,health,aandacht,meldingen,buiten")).json()
        finally:
            event.remove(Engine, "before_cursor_execute", count)
        assert r["fouten"] == {}
        r["delen"]["aandacht"].pop("at")
        return r["delen"], len(seen)
    with_preload, n = await ask()
    assert n <= 20, seen

    async def nothing(db, keys, prefixes=()):
        return None
    monkeypatch.setattr(appstate, "preload", nothing)
    without, old = await ask()
    assert old >= 2 * n and with_preload == without
