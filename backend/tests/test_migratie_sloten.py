"""Migraties met meer nodes (databaseonderzoek 23/12, DB-05 en DB-06): twee tegelijk mag, en een migratie die op een
tabel wacht, houdt de andere vragen op die tabel niet tegen."""

import asyncio
import os
import sys
import time

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from .conftest import BACKEND, TEST_DB
from .test_migraties_met_gegevens import alembic, aparte_database

pytestmark = pytest.mark.skipif(TEST_DB.startswith("sqlite"), reason="sloten bestaan alleen op PostgreSQL")


async def _start(url, *args: str) -> asyncio.subprocess.Process:
    env = {**os.environ, "HOMEPAGE_DATABASE_URL": url.render_as_string(hide_password=False)}
    return await asyncio.create_subprocess_exec(sys.executable, "-m", "alembic", *args, cwd=BACKEND, env=env,
                                                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)


async def _klaar(proc) -> str:
    async with asyncio.timeout(120):
        out = (await proc.communicate())[0].decode()
    assert proc.returncode == 0, out[-3000:]
    return out


async def test_twee_nodes_migreren_tegelijk():
    async with aparte_database("samen") as url:
        procs = [await _start(url, "upgrade", "head") for _ in range(3)]
        outs = await asyncio.gather(*map(_klaar, procs))
        # Eén doet het werk, de andere vinden niets meer te doen.
        assert sum("Running upgrade" in o for o in outs) == 1


async def test_wachtende_migratie_laat_andere_vragen_door():
    async with aparte_database("wacht") as url:
        alembic(url, "upgrade", "0048")
        e = create_async_engine(url)
        try:
            async with e.connect() as bezig, e.connect() as lezer:
                await bezig.execute(text("SELECT count(*) FROM users"))  # een andere node met een open transactie
                proc = await _start(url, "upgrade", "0049")
                async with asyncio.timeout(60):  # tot de migratie op het slot van users wacht
                    while not (await lezer.execute(text(
                            "SELECT count(*) FROM pg_locks WHERE NOT granted AND relation = 'users'::regclass"))).scalar():
                        await lezer.commit()
                        await asyncio.sleep(0.1)
                await lezer.commit()
                start = time.monotonic()
                async with asyncio.timeout(20):
                    await lezer.execute(text("SELECT count(*) FROM users"))
                await lezer.commit()
                assert time.monotonic() - start < 10 and proc.returncode is None
                await bezig.commit()
                assert "opnieuw proberen" in await _klaar(proc)
                await lezer.execute(text("SELECT kleurmodus FROM users"))
        finally:
            await e.dispose()
