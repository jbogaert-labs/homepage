"""Databaseonderzoek DB-03: twee workers op dezelfde database mogen niets dubbel doen."""
import asyncio
import os
from datetime import datetime, timezone

import httpx
import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db import get_db, make_engine
from app.main import app
from app.models import AppState, HealRule, ServiceState
from app.monitoring import eenworker, healing, upgrade
from app.monitoring.checks import HttpClients

from .test_integrations import _group, _svc

pg = pytest.mark.skipif(not os.environ.get("HOMEPAGE_TEST_DATABASE_URL", "").startswith("postgres"), reason="met PostgreSQL")


@pytest.fixture
async def engine(client):
    agen = app.dependency_overrides[get_db]()
    db = await anext(agen)
    yield db.bind
    await agen.aclose()


async def _kill(engine, lock):
    pid = (await lock.conn.execute(text("SELECT pg_backend_pid()"))).scalar()
    async with engine.connect() as c:
        await c.execute(text("SELECT pg_terminate_backend(:p)"), {"p": pid})


@pg
async def test_maar_een_worker_heeft_het_slot(engine):
    a, b = eenworker.Lock(engine), eenworker.Lock(engine)
    try:
        assert await a.check() is True and await a.check() is True
        assert await b.check() is False and not b.held
        # De verbinding van a valt weg: geen slot meer, en b krijgt het.
        await _kill(engine, a)
        assert await a.check() is None and not a.held
        assert await b.check() is True
        assert await a.check() is False
        # Valt die van b weg zonder dat iemand anders het neemt, dan neemt hij het zelf weer.
        await a.release()
        await _kill(engine, b)
        assert await b.check() is None
        assert await b.check() is True
    finally:
        await a.release()
        await b.release()


@pg
async def test_worker_stopt_als_een_andere_het_overneemt(engine, monkeypatch):
    monkeypatch.setattr(eenworker, "EVERY", 0.05)

    class Fake:
        stopped = False

        async def run(self):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                self.stopped = True
    started, w = asyncio.Event(), Fake()
    other, locks = eenworker.Lock(engine), []

    class Seen(eenworker.Lock):
        def __init__(self, engine):
            super().__init__(engine)
            locks.append(self)
    monkeypatch.setattr(eenworker, "Lock", Seen)
    assert await other.check()
    task = asyncio.create_task(eenworker.run(engine, w))
    try:
        await asyncio.sleep(0.3)
        assert not started.is_set()  # de andere draait: wachten
        await other.release()
        await asyncio.wait_for(started.wait(), 5)
        assert w.may_run()
        # Weg, en de andere is er eerst bij.
        real = locks[0]._try

        async def slow():
            if locks[0].conn is None:
                assert await other.check()
            return await real()
        monkeypatch.setattr(locks[0], "_try", slow)
        await _kill(engine, locks[0])
        with pytest.raises(eenworker.Taken):
            await asyncio.wait_for(task, 10)
        assert w.stopped and not w.may_run()
    finally:
        task.cancel()
        await other.release()


async def test_sqlite_of_een_proces_zonder_slot():
    e = make_engine("sqlite+aiosqlite://")
    lock = eenworker.Lock(e)
    assert lock.held and await lock.check()
    await lock.release()
    await e.dispose()


@pg
async def test_zelfherstel_van_twee_workers_een_keer(authed, engine, monkeypatch):
    sid = await _svc(authed, await _group(authed), "", "http://plex.example.com", name="Plex")
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db:
        st = await db.get(ServiceState, sid)
        if st is None:
            st = ServiceState(service_id=sid)
            db.add(st)
        st.fail_count, st.quiet = 5, False
        db.add(HealRule(service_id=sid, enabled=True, after=3, action={"kind": "ssh"}, fired=[]))
        await db.commit()
    ran = []

    async def prepare(db, action, http):
        await asyncio.sleep(0.2)  # zeker tegelijk

        async def go():
            ran.append(1)
            return "herstart"
        return healing.Prepared([], [], go, None)
    monkeypatch.setattr(healing, "prepare", prepare)
    monkeypatch.setattr(healing, "describe", lambda a: "herstart")
    http = HttpClients(httpx.MockTransport(lambda r: httpx.Response(200)))
    await asyncio.gather(*(healing.check(maker, sid, http) for _ in range(2)))
    assert ran == [1]
    async with maker() as db:
        assert len((await db.execute(select(HealRule))).scalar_one().fired) == 1


@pg
async def test_nachtelijke_updates_van_twee_workers_een_keer(engine, monkeypatch):
    maker = async_sessionmaker(engine, expire_on_commit=False)
    begun = []

    async def settings(db):
        return {"auto": True, "hour": 3, "proef": False}

    async def create_runs(db, keys, **kw):
        begun.append(1)
        await asyncio.sleep(0.2)
        return [], []
    monkeypatch.setattr(upgrade, "settings", settings)
    monkeypatch.setattr(upgrade, "create_runs", create_runs)
    now = datetime(2026, 12, 23, 3, 1, tzinfo=timezone.utc)
    await asyncio.gather(*(upgrade.auto_updates(maker, None, now) for _ in range(2)))
    await upgrade.auto_updates(maker, None, now)
    assert begun == [1]
    async with maker() as db:
        assert (await db.get(AppState, upgrade.AUTO_KEY)).value == {"date": "2026-12-23"}
