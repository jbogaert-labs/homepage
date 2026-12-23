"""Nachtelijke back-up van de database in Docker (review van 0.10.2: in Docker liep er geen enkele back-up).

Op Debian start systemd elke nacht homepage-backup (deploy/homepage-backup.sh) als gebruiker postgres. In Docker is
er geen systemd: de worker voert hetzelfde script uit, met de verbinding uit HOMEPAGE_DATABASE_URL, naar het volume
backups (/var/backups/homepage). Elk uur kijkt hij of de dump van vandaag er al is; de eerste van de dag na 03:30
(of meteen als de laatste ouder is dan 26 uur). De zelfcontrole (selfcheck) kijkt de dumps daarna na zoals op Debian.

Databaseonderzoek DB-08, ook zoals op Debian:
- voor een update die de database migreert, maakt de API-container eerst een dump (voor-update-*.dump, dockerstart.py);
- elke 1e van de maand vanaf 04:15 zet de worker de nieuwste dump terug in een tijdelijke database
  (deploy/homepage-backuptest.sh). Nu testen: python -m app.health.dockerbackup
"""

import asyncio
import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import unquote, urlsplit

from ..config import get_settings
from .selfcheck import list_dumps, read_restore

log = logging.getLogger("homepage.dockerbackup")

EVERY = 3600
TIMEOUT = 1800
SCRIPT = Path("/app/deploy/homepage-backup.sh")
AFTER = (3, 30)
TEST_SCRIPT = Path("/app/deploy/homepage-backuptest.sh")
TEST_AFTER = (4, 15)
# Het script stopt zelf na een uur; dit is voor als dat niet lukt.
TEST_TIMEOUT = 4200
BEFORE_UPDATE = "voor-update-*.dump"
BEFORE_UPDATE_KEEP = 3


def pg_env(url: str) -> dict[str, str]:
    """PGHOST, PGPORT, PGUSER, PGPASSWORD en PGDATABASE uit een SQLAlchemy-URL (postgresql+asyncpg://...)."""
    u = urlsplit(url.replace("postgresql+asyncpg://", "postgresql://", 1))
    env = {"PGDATABASE": unquote(u.path.lstrip("/")) or "homepage"}
    if u.hostname:
        env["PGHOST"] = u.hostname
    if u.port:
        env["PGPORT"] = str(u.port)
    if u.username:
        env["PGUSER"] = unquote(u.username)
    if u.password:
        env["PGPASSWORD"] = unquote(u.password)
    return env


def due(folder: Path, now: datetime) -> bool:
    """Is er een nieuwe dump nodig? now: lokale tijd (HOMEPAGE_TIMEZONE)."""
    dumps = list_dumps(folder)
    names = {d["name"] for d in dumps}
    if f"homepage-{now.date().isoformat()}.dump" in names:
        return False
    try:
        newest = datetime.fromisoformat(dumps[0]["at"]) if dumps else None
    except (KeyError, ValueError):
        newest = None
    if newest is None or now - newest > timedelta(hours=26):
        return True
    return (now.hour, now.minute) >= AFTER


async def _script(script: Path, what: str, timeout: int, **extra: str) -> None:
    """Een script van deploy/ met de verbinding van de app. Gooit RuntimeError als het mislukt."""
    s = get_settings()
    env = {**os.environ, **pg_env(s.database_url), "BACKUP_DIR": str(s.backup_dir), **extra}
    proc = await asyncio.create_subprocess_exec("sh", str(script), env=env, stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise RuntimeError(f"{what} duurde langer dan {timeout // 60} minuten") from None
    if proc.returncode != 0:
        text = (err or out or b"").decode(errors="replace").strip()[-1500:]
        raise RuntimeError(f"{what} mislukt (code {proc.returncode}): {text}")


def _docker() -> bool:
    return get_settings().beheerd_door.strip().lower() == "docker"


async def run_docker_backup() -> str | None:
    """Een dump maken als het tijd is. Geeft de naam van de nieuwe dump, of None (niet in Docker of niet nodig)."""
    if not _docker():
        return None
    folder = get_settings().backup_dir
    # Bestandssysteem buiten de event loop: een trage NFS-mount mag de checks niet ophouden.
    if not await asyncio.to_thread(SCRIPT.is_file) or not await asyncio.to_thread(due, folder, datetime.now().astimezone()):
        return None
    # Een testdatabase die bleef staan toen de container stopte, mag weg: deze taak loopt nooit samen met de test.
    await _script(SCRIPT, "back-up van de database", TIMEOUT, BACKUPTEST_STATUS="inactive")
    newest = await asyncio.to_thread(list_dumps, folder)
    name = newest[0]["name"] if newest else None
    log.info("back-up van de database gemaakt: %s", name)
    return name


def test_due(folder: Path, now: datetime) -> bool:
    """Is de test van de back-up aan de beurt? Elke maand vanaf de 1e om 04:15, en meteen als hij er nog nooit was."""
    if not list_dumps(folder):
        return False
    last = read_restore(folder)
    if last is None:
        return True
    at = datetime.fromisoformat(last["at"]).astimezone(now.tzinfo)
    first = now.replace(day=1, hour=TEST_AFTER[0], minute=TEST_AFTER[1], second=0, microsecond=0)
    return at < first <= now


async def run_docker_backuptest(force: bool = False) -> bool:
    """De nieuwste dump terugzetten in een tijdelijke database, als het tijd is. Het resultaat komt in het bestand dat
    de zelfcontrole leest (selfcheck.read_restore)."""
    if not _docker():
        return False
    folder = get_settings().backup_dir
    if not await asyncio.to_thread(TEST_SCRIPT.is_file) or \
            not (force or await asyncio.to_thread(test_due, folder, datetime.now().astimezone())):
        return False
    await _script(TEST_SCRIPT, "test van de back-up", TEST_TIMEOUT,
                  HERSTELFOUTEN=str(TEST_SCRIPT.with_name("herstelfouten.sh")),
                  DUMPINFO=str(TEST_SCRIPT.with_name("dumpinfo.sh")),
                  # De schijf van de database is hier niet te zien; het volume met de back-ups staat meestal op dezelfde.
                  BACKUPTEST_DF_PATH=str(folder))
    return True


async def run_nightly() -> None:
    """De taak van de worker, elk uur: eerst de dump, dan (één keer per maand) de test."""
    try:
        await run_docker_backup()
    finally:
        await run_docker_backuptest()


async def backup_before_update(current: str) -> Path:
    """Een dump van voor de migraties, met de versie van de database in de naam. De 3 nieuwste blijven. Start de
    container steeds opnieuw (een migratie die mislukt), dan volstaat die van het voorbije uur."""
    folder = get_settings().backup_dir
    now = datetime.now().astimezone()
    dumps = sorted(folder.glob(BEFORE_UPDATE), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in dumps:
        if p.name.startswith(f"voor-update-{current}-") and now.timestamp() - p.stat().st_mtime < 3600:
            return p
    name = f"voor-update-{current}-{now:%Y%m%d-%H%M%S}.dump"
    await _script(SCRIPT, "back-up voor de update", TIMEOUT, BACKUP_NAAM=name)
    for p in dumps[BEFORE_UPDATE_KEEP - 1:]:
        p.unlink(missing_ok=True)
    return folder / name


if __name__ == "__main__":
    if not asyncio.run(run_docker_backuptest(force=True)):
        sys.exit("Alleen in Docker; op Debian: systemctl start homepage-backuptest")
    found = read_restore(get_settings().backup_dir) or {}
    print(found.get("status"), found.get("why") or "")
