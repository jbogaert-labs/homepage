"""Back-up van de database in Docker (verbeterplan v0.11, verbetering 1).

Op Debian doen systemd-timers dit (deploy/homepage-backup.timer en homepage-backuptest.timer). In Docker draait geen
systemd: daar start de worker dezelfde scripts zelf, op dezelfde momenten.

- Elke nacht om 03:30 (lokale tijd, HOMEPAGE_TIMEZONE): homepage-backup, een pg_dump zonder de logregels in
  /var/backups/homepage (het volume backups). De 5 nieuwste blijven. Was de worker op dat uur niet aan, dan meteen bij
  de start (zoals Persistent=true bij de timer); een nieuwe installatie krijgt zo ook meteen haar eerste dump.
- Elke 1e van de maand om 04:15: homepage-backuptest, de nieuwste dump terugzetten in een testdatabase en nakijken. De
  zelfcontrole leest het resultaat (selfcheck.read_restore), net als op Debian.
- Voor elke migratie (de entrypoint van de api, bij een nieuwe versie van het image): een volledige kopie
  voor-update-*.dump, zodat een mislukte update terug te draaien is.

Met de hand, op de host in de map van compose.yaml:
    docker compose exec worker python -m app.health.dockerbackup back-up
    docker compose exec worker python -m app.health.dockerbackup test
"""

import asyncio
import fcntl
import logging
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.engine import make_url

from ..config import get_settings

log = logging.getLogger("homepage.health")

STATE_KEY = "dockerbackup"
BACKUP_SCRIPT = "/usr/local/sbin/homepage-backup"
TEST_SCRIPT = "/usr/local/sbin/homepage-backuptest"
# Dezelfde uren als de timers op Debian.
BACKUP_AT = (3, 30)
TEST_AT = (1, 4, 15)  # dag, uur, minuut
# Mislukt de nachtelijke dump, dan na een uur opnieuw (niet elke minuut: pg_dump belast de database).
RETRY = timedelta(hours=1)
BACKUP_TIMEOUT = 4 * 3600
# homepage-backuptest stopt zichzelf na BACKUPTEST_TIMEOUT (3600 s); iets meer, zoals homepage-backuptest.service.
TEST_TIMEOUT = 3600 + 600
# Kopieën van voor een migratie: deze plus de vorige blijven staan (zoals install.sh).
VOOR_UPDATE_KEEP = 1
# Fouten van pg_dump die alleen pech met het moment zijn (TimescaleDB verving een chunk): opnieuw, tot 3 keer.
RACE = ('" does not exist', "could not open relation with OID", "cache lookup failed for relation")
LOCK_FILE = ".dockerbackup.lock"
CMD_BACKUP = "docker compose exec worker python -m app.health.dockerbackup back-up"
CMD_TEST = "docker compose exec worker python -m app.health.dockerbackup test"
CMD_LOGS = "docker compose logs worker | grep -i back-up"


def in_docker() -> bool:
    """Draait dit in het image van compose.yaml? Het image zet HOMEPAGE_BEHEERD_DOOR=docker (Dockerfile)."""
    return get_settings().beheerd_door.strip().lower() == "docker"


def pg_env(url: str | None = None) -> dict[str, str]:
    """De gewone PostgreSQL-variabelen (PGHOST, ...) uit HOMEPAGE_DATABASE_URL, voor pg_dump, psql en de scripts."""
    u = make_url(url or get_settings().database_url)
    env = {"PGDATABASE": u.database or "homepage"}
    host = u.host or u.query.get("host")
    if isinstance(host, (tuple, list)):
        host = host[0]
    for k, v in (("PGHOST", host), ("PGPORT", u.port), ("PGUSER", u.username), ("PGPASSWORD", u.password)):
        if v:
            env[k] = str(v)
    return env


def _env(extra: dict | None = None) -> dict[str, str]:
    s = get_settings()
    env = {**os.environ, **pg_env(), "BACKUP_DIR": str(s.backup_dir)}
    # Geen datadirectory van PostgreSQL in deze container: de test meet de schijf van de back-ups. Met de volumes van
    # Docker is dat meestal dezelfde schijf als die van de database (/var/lib/docker/volumes).
    env.setdefault("BACKUPTEST_DF_PATH", str(s.backup_dir))
    return {**env, **(extra or {})}


# --- wanneer ------------------------------------------------------------------------------------------------------

def backup_slot(now: datetime) -> datetime:
    """Het laatste moment waarop de nachtelijke dump hoorde te lopen (vandaag of gisteren 03:30, lokale tijd)."""
    local = now.astimezone()
    slot = local.replace(hour=BACKUP_AT[0], minute=BACKUP_AT[1], second=0, microsecond=0)
    return slot if slot <= local else slot - timedelta(days=1)


def test_slot(now: datetime) -> datetime:
    """Het laatste moment waarop de maandelijkse test hoorde te lopen (de 1e van deze of de vorige maand, 04:15)."""
    local = now.astimezone()
    slot = local.replace(day=TEST_AT[0], hour=TEST_AT[1], minute=TEST_AT[2], second=0, microsecond=0)
    if slot > local:
        prev = slot - timedelta(days=1)  # de laatste dag van de vorige maand
        slot = prev.replace(day=TEST_AT[0])
    return slot


def _at(v: dict, key: str) -> datetime | None:
    try:
        return datetime.fromisoformat(v[key]) if v.get(key) else None
    except (TypeError, ValueError):
        return None


def backup_due(state: dict, now: datetime) -> bool:
    """Geen gelukte dump sinds het laatste moment van 03:30, en de laatste poging is meer dan een uur oud. Nog nooit
    gelopen: meteen."""
    b = state.get("backup") or {}
    ok, tried = _at(b, "ok_at"), _at(b, "at")
    if ok and ok >= backup_slot(now):
        return False
    return not tried or now - tried >= RETRY


def test_due(state: dict, now: datetime) -> bool:
    """Op de 1e van de maand om 04:15, of later als de worker toen niet aan stond. Niet bij de eerste start: dan is er
    nog geen dump om te testen (op Debian loopt de eerste test ook pas op de volgende 1e)."""
    t = state.get("test") or {}
    since = _at(state, "since")
    tried = _at(t, "at")
    slot = test_slot(now)
    return bool(since and since < slot and (not tried or tried < slot))


# --- uitvoeren ----------------------------------------------------------------------------------------------------

@contextmanager
def _lock(folder: Path):
    """Eén back-up of test tegelijk, ook met de hand (docker compose exec) naast de worker. Gooit BlockingIOError als
    er al een loopt."""
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / LOCK_FILE, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


async def run_script(script: str, limit: int) -> tuple[bool, str]:
    """Een van de scripts uit deploy/ draaien (umask 027, zoals UMask= bij de diensten). (gelukt, wat het schreef)."""
    try:
        with _lock(get_settings().backup_dir):
            proc = await asyncio.create_subprocess_exec(
                "sh", "-c", 'umask 027; exec sh "$0"', script, env=_env(),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            try:
                out, _ = await asyncio.wait_for(proc.communicate(), limit)
            except (asyncio.TimeoutError, asyncio.CancelledError) as e:
                proc.kill()
                await proc.wait()
                if isinstance(e, asyncio.CancelledError):
                    raise
                return False, f"duurde langer dan {limit // 60} min"
    except BlockingIOError:
        return False, "er loopt al een back-up of test"
    except OSError as e:
        return False, f"{script} start niet: {e}"
    text = out.decode(errors="replace").strip()
    return proc.returncode == 0, text[-2000:]


async def run(maker, now: datetime | None = None) -> None:
    """Vanuit de worker, elke minuut: de nachtelijke dump en de maandelijkse test als ze aan de beurt zijn."""
    from ..db import ensure_state
    from ..models import AppState

    if not in_docker():
        return
    now = now or datetime.now(timezone.utc)
    async with maker() as db:
        st = await db.get(AppState, STATE_KEY)
        state = dict(st.value or {}) if st else {}
    if not state.get("since"):
        state["since"] = now.isoformat()
    changed = not st

    if backup_due(state, now):
        log.info("Back-up van de database (Docker): homepage-backup start")
        ok, out = await run_script(BACKUP_SCRIPT, BACKUP_TIMEOUT)
        b = dict(state.get("backup") or {})
        b["at"] = datetime.now(timezone.utc).isoformat()
        b["why"] = None if ok else (out.splitlines() or ["onbekende fout"])[-1][:300]
        if ok:
            b["ok_at"] = b["at"]
            log.info("Back-up van de database (Docker) klaar%s", f": {out}" if out else "")
        else:
            log.error("Back-up van de database (Docker) mislukt, opnieuw over een uur: %s", out)
        state["backup"] = b
        changed = True

    if test_due(state, now):
        log.info("Test van de back-up (Docker): homepage-backuptest start")
        ok, out = await run_script(TEST_SCRIPT, TEST_TIMEOUT)
        # Het resultaat zelf staat in backuptest (selfcheck.read_restore); hier alleen dat hij liep.
        state["test"] = {"at": datetime.now(timezone.utc).isoformat(), "why": None if ok else out[-300:]}
        if not ok:
            log.error("Test van de back-up (Docker) liep niet: %s", out)
        changed = True

    if changed:
        async with maker() as db:
            row = await ensure_state(db, STATE_KEY)
            row.value = state
            await db.commit()


# --- voor een migratie (entrypoint) -------------------------------------------------------------------------------

def _psql(sql: str) -> str:
    # Vaste opdracht met vaste SQL uit deze module, geen invoer van buitenaf; psql staat in het PATH van het image.
    r = subprocess.run(["psql", "-XAtq", "-v", "ON_ERROR_STOP=1", "-c", sql],  # noqa: S603, S607
                       env=_env(), capture_output=True, text=True, timeout=60, check=False)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or f"psql stopte met {r.returncode}")
    return r.stdout.strip()


def _heads() -> set[str]:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    return set(ScriptDirectory.from_config(cfg).get_heads())


def pg_dump_full(target: Path, wait: float = 5) -> None:
    """Volledige pg_dump -Fc naar target, eerst naar target.tmp (zoals kopie_maken in install.sh). Gooit RuntimeError."""
    import time

    tmp = target.with_name(target.name + ".tmp")
    fout = ""
    for poging in range(3):
        r = subprocess.run(["pg_dump", "-Fc", "-f", str(tmp)],  # noqa: S603, S607 - zoals _psql
                           env=_env(), capture_output=True, text=True, check=False)
        if r.returncode == 0:
            os.replace(tmp, target)
            return
        fout = r.stderr.strip()
        if not any(x in fout for x in RACE) or poging == 2:
            break
        print(f"{fout}\nEen tabel veranderde tijdens de kopie (TimescaleDB), opnieuw.", file=sys.stderr)
        time.sleep(wait)
    tmp.unlink(missing_ok=True)
    raise RuntimeError(fout or "pg_dump mislukt")


def voor_migratie() -> int:
    """Voor alembic upgrade head in de entrypoint: verandert de migratieversie, dan eerst een volledige kopie
    (voor-update-JJJJMMDD-UUMMSS.dump). 0: klaar of niet nodig; 1: kopie mislukt, dan niet migreren.
    HOMEPAGE_MIGRATIE_ZONDER_KOPIE=1 slaat de kopie over (bv. als de schijf vol is en je zelf een kopie hebt)."""
    from ..config import apply_timezone

    apply_timezone()  # de tijd in de naam van de kopie in HOMEPAGE_TIMEZONE, zoals de nachtelijke dumps
    bk = get_settings().backup_dir
    try:
        if _psql("SELECT to_regclass('public.alembic_version') IS NOT NULL") != "t":
            return 0  # nieuwe database: niets om te bewaren
        cur = _psql("SELECT string_agg(version_num, ',' ORDER BY version_num) FROM alembic_version")
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        print(f"Migratieversie niet te lezen: {e}", file=sys.stderr)
        return 1
    have = {x for x in cur.split(",") if x}
    if not have or have == _heads():
        return 0
    if os.environ.get("HOMEPAGE_MIGRATIE_ZONDER_KOPIE", "").strip() == "1":
        print("HOMEPAGE_MIGRATIE_ZONDER_KOPIE=1: database bijwerken zonder kopie vooraf.")
        return 0
    print(f"Nieuwe migratieversie ({cur} → {','.join(sorted(_heads()))}): eerst een kopie van de database.")
    # De vorige kopie blijft staan, de oudere gaan weg: eerst opruimen, dan is er meer plaats.
    old = sorted(bk.glob("voor-update-*.dump"), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in old[VOOR_UPDATE_KEEP:]:
        for x in (p, p.with_name(p.name + ".versie")):
            x.unlink(missing_ok=True)
    try:
        nodig = int(_psql("SELECT pg_database_size(current_database()) - coalesce((SELECT sum(pg_relation_size(oid)) "
                          "FROM pg_class WHERE relkind = 'i'), 0) + 64 * 1024 * 1024"))
        vrij = shutil.disk_usage(bk).free
        if vrij < nodig:
            print(f"Te weinig plaats in {bk} voor een kopie van de database: {vrij >> 20} MB vrij, ongeveer "
                  f"{nodig >> 20} MB nodig. Ruim oude dumps op (docker compose run --rm --no-deps --entrypoint '' api "
                  f"ls -l {bk}), of start eenmalig met HOMEPAGE_MIGRATIE_ZONDER_KOPIE=1 als je zelf een kopie hebt.",
                  file=sys.stderr)
            return 1
        target = bk / f"voor-update-{datetime.now(timezone.utc).astimezone():%Y%m%d-%H%M%S}.dump"
        old_mask = os.umask(0o027)
        try:
            pg_dump_full(target)
            ts = _psql("SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'")
            size = _psql("SELECT pg_database_size(current_database())")
            target.with_name(target.name + ".versie").write_text(
                f"alembic={cur}\ntimescaledb={ts}\ngrootte={size}\n")
        finally:
            os.umask(old_mask)
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as e:
        print(f"Kopie van de database mislukt, de database blijft op de vorige versie: {e}", file=sys.stderr)
        return 1
    print(f"Kopie van de database: {target}")
    return 0


def _main(argv: list[str]) -> int:
    what = argv[0] if argv else ""
    if what == "voor-migratie":
        return voor_migratie()
    if what in ("back-up", "test"):
        ok, out = asyncio.run(run_script(BACKUP_SCRIPT if what == "back-up" else TEST_SCRIPT,
                                         BACKUP_TIMEOUT if what == "back-up" else TEST_TIMEOUT))
        if out:
            print(out)
        if what == "test":
            from .selfcheck import RESTORE_FILE
            try:
                print((get_settings().backup_dir / RESTORE_FILE).read_text().strip())
            except OSError:
                pass
        return 0 if ok else 1
    print("gebruik: python -m app.health.dockerbackup back-up | test | voor-migratie", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
