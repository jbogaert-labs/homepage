"""Databaseonderzoek DB-08: in Docker een dump voor een update die de database migreert, en de maandelijkse test."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import dockerstart
from app.config import get_settings
from app.health import dockerbackup as dbk, selfcheck as sc

DEPLOY = Path(__file__).resolve().parents[2] / "deploy"
pg = pytest.mark.skipif(not os.environ.get("HOMEPAGE_TEST_DATABASE_URL", "").startswith("postgres"), reason="met PostgreSQL")


def test_wanneer_de_test(tmp_path):
    tz = timezone(timedelta(hours=1))
    now = datetime(2026, 12, 23, 12, 0, tzinfo=tz)
    assert not dbk.test_due(tmp_path, now)  # nog geen dump
    (tmp_path / "homepage-2026-12-23.dump").write_bytes(b"x")
    assert dbk.test_due(tmp_path, now)  # nog nooit getest

    def last(at):
        (tmp_path / sc.RESTORE_FILE).write_text(f"at={at.isoformat()}\nok=1\n")
    last(datetime(2026, 12, 1, 3, 20, tzinfo=timezone.utc))
    assert not dbk.test_due(tmp_path, now)
    assert not dbk.test_due(tmp_path, datetime(2027, 1, 1, 4, 10, tzinfo=tz))
    assert dbk.test_due(tmp_path, datetime(2027, 1, 1, 4, 15, tzinfo=tz))
    assert dbk.test_due(tmp_path, datetime(2027, 1, 9, 1, 0, tzinfo=tz))  # stond uit op de 1e


async def test_dump_voor_de_update_een_per_uur_en_drie_bewaard(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    made = []

    async def script(path, what, timeout, **extra):
        made.append(extra["BACKUP_NAAM"])
        (tmp_path / extra["BACKUP_NAAM"]).write_bytes(b"x")
    monkeypatch.setattr(dbk, "_script", script)
    for i in range(4):
        f = tmp_path / f"voor-update-004{i}-20261201-00000{i}.dump"
        f.write_bytes(b"x")
        t = datetime.now().timestamp() - (10 - i) * 86400
        os.utime(f, (t, t))
    first = await dbk.backup_before_update("0047")
    assert [first.name] == made and len(list(tmp_path.iterdir())) == 3 and first.exists()
    # De container start opnieuw omdat de migratie mislukt: niet nog eens.
    assert await dbk.backup_before_update("0047") == first and len(made) == 1


def test_mislukte_dump_houdt_de_update_tegen(monkeypatch, capsys):
    async def fail():
        raise RuntimeError("back-up voor de update mislukt (code 1): schijf vol")
    monkeypatch.setattr(dockerstart, "_backup", fail)
    monkeypatch.delenv("HOMEPAGE_SKIP_UPDATE_BACKUP", raising=False)
    assert dockerstart.main(["backup"]) == 1
    err = capsys.readouterr().err
    assert "schijf vol" in err and "HOMEPAGE_SKIP_UPDATE_BACKUP=1" in err
    monkeypatch.setenv("HOMEPAGE_SKIP_UPDATE_BACKUP", "1")
    assert dockerstart.main(["backup"]) == 0


def test_in_het_image_en_voor_de_migratie():
    sh = (DEPLOY / "docker" / "app-entrypoint.sh").read_text()
    assert sh.index("app.dockerstart backup") < sh.index("alembic upgrade head") and "set -eu" in sh
    docker = (DEPLOY.parent / "Dockerfile").read_text()
    for f in ("homepage-backup.sh", "homepage-backuptest.sh", "herstelfouten.sh", "dumpinfo.sh"):
        assert f"deploy/{f}" in docker
    assert "${BACKUP_COPY_DIR:-nocopy}:/mnt/homepage-backup" in (DEPLOY.parent / "compose.yaml").read_text()


@pg
async def test_echt_dump_voor_de_update_en_hersteltest(tmp_path, monkeypatch):
    from .test_backuptest import _env
    from .test_migraties_met_gegevens import alembic, aparte_database, bouw

    async with aparte_database("dockerbk") as url:
        env = await _env(tmp_path / "bk", url)
        s, bk = get_settings(), tmp_path / "bk"
        for k in ("PATH", "BACKUPTEST_MAX_PCT"):
            monkeypatch.setenv(k, env[k])
        monkeypatch.setattr(s, "database_url", url.render_as_string(hide_password=False))
        monkeypatch.setattr(s, "backup_dir", bk)
        monkeypatch.setattr(s, "beheerd_door", "docker")
        monkeypatch.setattr(dbk, "SCRIPT", DEPLOY / "homepage-backup.sh")
        monkeypatch.setattr(dbk, "TEST_SCRIPT", DEPLOY / "homepage-backuptest.sh")
        monkeypatch.delenv("HOMEPAGE_SKIP_UPDATE_BACKUP", raising=False)

        assert await dockerstart._pending() is None  # lege database: een nieuwe installatie
        await bouw(url)
        old = await dockerstart._pending()
        assert old
        assert await asyncio.to_thread(dockerstart.main, ["backup"]) == 0
        [dump] = bk.glob("voor-update-*.dump")
        assert dump.name.startswith(f"voor-update-{old}-") and dump.stat().st_size > 1000
        alembic(url, "upgrade", "head")
        assert await dockerstart._pending() is None
        assert await asyncio.to_thread(dockerstart.main, ["backup"]) == 0
        assert len(list(bk.glob("voor-update-*.dump"))) == 1

        # De worker: eerst de nachtelijke dump, dan de test ervan.
        await dbk.run_nightly()
        r = sc.read_restore(bk)
        assert r["status"] == "ok", (r, (bk / "backuptest.log").read_text())
        assert r["dump"].startswith("homepage-") and r["tables"]["users"] > 0
        assert not await dbk.run_docker_backuptest()  # deze maand al gedaan
