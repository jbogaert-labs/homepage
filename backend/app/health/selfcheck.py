"""De homepage bewaakt zichzelf: leeft de worker, is er een recente en leesbare back-up van de database, lukt het
terugzetten ervan (de maandelijkse test, deploy/homepage-backuptest.sh), hoe groot is de database, hoe vol de schijf,
telt de worker de checks nog per uur op, en staat er een kopie van back-up én sleutel buiten de container.

De kopie van secret.key wordt versleuteld met een wachtzin die alleen jij kent (scrypt + AES-GCM); de wachtzin
zelf wordt nergens bewaard. Terugzetten: python -m app.health.selfcheck decrypt secret.key.enc > secret.key
"""

import asyncio
import contextlib
import base64
import hashlib
import json
import logging
import os
import re
import shlex
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from .. import nodesleutel
from ..config import get_settings
from ..db import ensure_state
from ..deps import event, notify
from ..models import AppState
from ..nodestaat import per_node
from ..monitoring import rollup
from ..monitoring.checks import kill
from ..syslog import server as rxs
from . import tsjobs

log = logging.getLogger("homepage.health")

SELFCHECK_EVERY = 3600
HEARTBEAT_EVERY = 60
HEARTBEAT_KEY = "worker"
STATE_KEY = "selfcheck"
KEY_STATE = "offsite_key"
WORKER_STALE = timedelta(minutes=5)
BACKUP_STALE = timedelta(hours=36)
# Schijf: oranje vanaf 75% (dan ruimt de schijfbewaker oude logregels op), rood vanaf 90%.
DISK_WARN = 75
DISK_ERR = 90
TS_JOBS = ("Deze taken van TimescaleDB mislukken of liepen al meer dan 2 dagen niet. Oude checks, metingen en logregels "
           "blijven dan staan en de database groeit door. De reden staat in het log van PostgreSQL en in "
           "timescaledb_information.job_errors.")
GUARD_KEY = "diskguard"
# Het percentage is gebruikt/totaal. Op ext4 is 5% voor root gereserveerd: PostgreSQL vindt dan al rond 95% geen
# plaats meer, niet pas bij 100%.
DISK_FULL = ("Raakt de vrije ruimte op, dan stopt PostgreSQL (op ext4 al rond 95%: de rest is voor root). "
             "Ruim op of maak de schijf van de CT groter.")
OFFSITE_KEEP_DAYS = 30
# Zolang mag het duren om een dump helemaal te lezen.
FULL_READ_TIMEOUT = 1800
# De kopieën buiten de container zo vaak opnieuw lezen en vergelijken met hun controlesom.
OFFSITE_RECHECK = timedelta(hours=24)
MIN_PASSPHRASE = 12
# Het resultaat van de maandelijkse test van de back-up (deploy/homepage-backuptest.sh schrijft het in de map met
# back-ups). Is de laatste geslaagde test ouder dan RESTORE_STALE, dan loopt de timer niet (of is er nog geen).
RESTORE_FILE = "backuptest"
RESTORE_LOG = "backuptest.log"
RESTORE_STALE = timedelta(days=40)
RESTORE_RUN = "systemctl start homepage-backuptest"
RESTORE_RUN_DOCKER = "docker compose exec worker python -m app.health.dockerbackup"
RESTORE_STATUS = {"1": "ok", "0": "fout", "overgeslagen": "overgeslagen"}
KEY_STALE = ("secret.key veranderde nadat je de wachtzin instelde: met de sleutel in de kopie buiten de container zijn "
             "de nieuwe back-ups onleesbaar. Stel de wachtzin opnieuw in (hw → LabBeacon zelf).")
README = """Kopie van de database van LabBeacon, gemaakt door LabBeacon zelf.

homepage-JJJJ-MM-DD.dump  pg_dump -Fc van de database (dagelijks, {keep} dagen bewaard), zonder de logregels:
                          de tabel log_entries is na het terugzetten leeg
secret.key.enc            de sleutel waarmee wachtwoorden en API-sleutels in de database versleuteld zijn,
                          zelf versleuteld met jouw wachtzin
homepage-*.dump.sha256    de controlesom van die dump: sha256sum -c homepage-JJJJ-MM-DD.dump.sha256
instellingen.env          jouw instellingen uit /etc/homepage/homepage.env, zonder wachtwoorden: neem over wat je in
                          het nieuwe bestand wilt houden (poolgroottes, tijdzone, het adres van je proxy, ...)
noodplan.html             het noodplan (wat draait waar, back-ups, terugzetten), elke maandag bijgewerkt: open het
noodplan.md               in een browser en druk het af; noodplan.md is hetzelfde als platte tekst

Bij de laatste kopie: {versions}.

Terugzetten op een nieuwe container, als root, na install.sh (dat zet PostgreSQL, TimescaleDB en de code klaar). Na
een mislukte update in dezelfde container is het homepage-terugzetten.
  cd /opt/homepage/backend
  ../.venv/bin/python -m app.health.selfcheck decrypt /pad/naar/secret.key.enc > /etc/homepage/secret.key
  chown root:homepage /etc/homepage/secret.key && chmod 640 /etc/homepage/secret.key
  systemctl stop homepage-api homepage-worker homepage-syslog
  runuser -u postgres -- dropdb --force --if-exists homepage
  runuser -u postgres -- createdb -T template0 -E UTF8 --locale=C.UTF-8 -O homepage homepage
{ts_voor}  runuser -u postgres -- pg_restore -d homepage /pad/naar/homepage-JJJJ-MM-DD.dump 2> /root/pg_restore.log
{ts_na}  homepage-herstelfouten /root/pg_restore.log    # zonder uitvoer: in orde
  # De database bijwerken tot de versie van de code, zoals install.sh dat doet:
  set -a; . /etc/homepage/homepage.env; set +a
  runuser -u homepage -- env HOMEPAGE_DATABASE_URL="$HOMEPAGE_DATABASE_URL" ../.venv/bin/alembic upgrade head
  systemctl start homepage-api homepage-worker homepage-syslog
Loopt er iets mis: homepage-diagnose zet alles samen in één bestand.
"""


# --- worker leeft ---------------------------------------------------------------------------------------------

async def heartbeat(db: AsyncSession, started: datetime) -> None:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    from ..codeversie import CONTENT
    from ..codeversie import STARTED as code
    from ..models import this_node

    # node en inhoud: zo kan een andere node nagaan of de worker dezelfde versie draait (bugaudit M3).
    value = {"at": now.isoformat(), "started": started.isoformat(), "pid": os.getpid(), "code": code,
             "node": this_node(), "content": CONTENT}
    st = await db.get(AppState, HEARTBEAT_KEY)
    if st:
        st.value = value
    else:
        db.add(AppState(key=HEARTBEAT_KEY, value=value))
    from .. import nodesleutel

    await nodesleutel.worker_beat(db, now)


def worker_status(value: dict | None, now: datetime) -> dict:
    if not value or not value.get("at"):
        return {"ok": False, "at": None, "started": None, "why": "de worker heeft nog nooit gemeld dat hij draait"}
    at = datetime.fromisoformat(value["at"])
    ok = now - at < WORKER_STALE
    return {"ok": ok, "at": value["at"], "started": value.get("started"),
            "why": None if ok else f"laatste teken van leven {int((now - at).total_seconds() // 60)} min geleden"}


def syslog_status(value: dict | None, now: datetime) -> dict | None:
    """De syslog-ontvanger, uit wat hij elke minuut bewaart (AppState "syslog:<node>"): draait hij nog, en wat raakte er
    het laatste etmaal niet in de database (loss, anders None). None als hij zich nog nooit meldde (bv. nog niet
    herstart na de update): dan ook geen alarm."""
    if not value or not value.get("at"):
        return None
    at = datetime.fromisoformat(value["at"])
    ok = now - at < WORKER_STALE
    loss = value.get("loss") or None
    recent = bool(loss and now - datetime.fromisoformat(loss["at"]) < timedelta(hours=rxs.LOSS_HOURS))
    return {**value, "ok": ok, "loss": loss if recent else None,
            "why": None if ok else f"laatste teken van leven {int((now - at).total_seconds() // 60)} min geleden"}


async def syslog_nodes(db: AsyncSession, now: datetime) -> list[dict]:
    """syslog_status van elke node, met zijn naam erbij ("" als er nog maar een gedeelde rij van een vorige versie is)."""
    return [{**s, "node": n} for n, v in (await per_node(db, rxs.STATE_KEY, now)).items() if (s := syslog_status(v, now))]


async def check_worker(db: AsyncSession) -> dict:
    """Vanuit de API: de worker kan zijn eigen dood niet melden, dus de API doet dat (één keer)."""
    now = datetime.now(timezone.utc)
    hb = await db.get(AppState, HEARTBEAT_KEY)
    status = worker_status(hb.value if hb else None, now)
    # Bugaudit 22/12 (L8): elke API-node bewaakt de worker. De rij vergrendelen, zodat maar één node de melding maakt
    # (de andere wacht en ziet dan dat ze er al is).
    await ensure_state(db, "worker_alert")
    flag = (await db.execute(select(AppState).where(AppState.key == "worker_alert").with_for_update()
                             .execution_options(populate_existing=True))).scalar_one_or_none()
    alerted = bool(flag and (flag.value or {}).get("down"))
    if hb and not status["ok"] and not alerted:
        notify(db, "De worker van LabBeacon draait niet",
               f"{status['why']}. Checks, meldingen en back-up-kopieën staan stil.\n"
               "Op de container: systemctl status homepage-worker; journalctl -u homepage-worker -n 50",
               level="err", source="homepage")
        await _set_flag(db, flag, True)
    elif status["ok"] and alerted:
        event(db, "gezondheid", "De worker van LabBeacon draait weer", level="ok")
        await _set_flag(db, flag, False)
    return status


async def _set_flag(db: AsyncSession, flag: AppState | None, down: bool) -> None:
    # Twee verzoeken tegelijk mogen niet allebei een nieuwe rij proberen toe te voegen.
    flag = flag or await ensure_state(db, "worker_alert")
    flag.value = {"down": down}


# --- back-ups -------------------------------------------------------------------------------------------------

def list_dumps(folder: Path) -> list[dict]:
    try:
        files = [p for p in folder.glob("homepage-*.dump") if p.is_file()]
    except OSError:
        return []
    out = []
    for p in files:
        st = p.stat()
        out.append({"name": p.name, "size": st.st_size,
                    "at": datetime.fromtimestamp(st.st_mtime, timezone.utc).replace(microsecond=0).isoformat()})
    return sorted(out, key=lambda d: d["at"], reverse=True)


def _pg_restore() -> str | Path | None:
    return shutil.which("pg_restore") or next(iter(sorted(Path("/usr/lib/postgresql").glob("*/bin/pg_restore"))), None)


async def _run_restore(*args: str, timeout: int) -> tuple[bool | None, str]:
    """pg_restore zonder database: (gelukt, uitvoer of de fout), gelukt = None als het niet na te gaan is."""
    exe = await asyncio.to_thread(_pg_restore)
    if not exe:
        return None, "pg_restore niet gevonden"
    try:
        proc = await asyncio.create_subprocess_exec(str(exe), *args, stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.PIPE)
    except OSError as e:
        return None, type(e).__name__
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout)
    except (asyncio.TimeoutError, asyncio.CancelledError) as e:
        await kill(proc)  # anders blijft pg_restore draaien
        if isinstance(e, asyncio.CancelledError):
            raise
        return None, type(e).__name__
    if proc.returncode != 0:
        return False, (err.decode(errors="replace").strip().splitlines() or ["onleesbaar"])[-1][:200]
    return True, out.decode(errors="replace")


async def verify_dump(path: Path) -> tuple[bool | None, str | None]:
    """Is de dump te lezen, van begin tot einde? pg_restore --list leest alleen de inhoudstafel, en die staat vooraan:
    een dump die halverwege afgekapt is, viel zo niet op. Daarna dus ook alle gegevens, naar /dev/null. Een database is
    er niet voor nodig."""
    ok, out = await _run_restore("--list", str(path), timeout=120)
    if not ok:
        return ok, out
    tables = sum(1 for line in out.splitlines() if " TABLE DATA " in line)
    if not tables:
        return False, "0 tabellen"
    ok, out = await _run_restore("-f", "/dev/null", str(path), timeout=FULL_READ_TIMEOUT)
    return (ok, f"{tables} tabellen") if ok else (ok, out)


def read_restore(folder: Path) -> dict | None:
    """Het resultaat van de laatste test van de back-up: regels key=value (deploy/homepage-backuptest.sh). None als de
    test er nog nooit was (of het bestand onleesbaar is)."""
    try:
        raw = (folder / RESTORE_FILE).read_text(errors="replace")
    except OSError:
        return None
    v = {}
    for line in raw.splitlines():
        k, _, x = line.partition("=")
        v[k.strip()] = x.strip()
    try:
        at = datetime.fromisoformat(v.get("at", "")).isoformat()
    except ValueError:
        return None
    tables = {}
    for part in v.get("tabellen", "").split(","):
        name, _, n = part.rpartition(":")
        if name and n.isdigit():
            tables[name[:63]] = int(n)
    secs = v.get("seconden", "")
    return {"at": at, "dump": v.get("dump", "")[:100] or None, "status": RESTORE_STATUS.get(v.get("ok", ""), "fout"),
            "why": v.get("why", "")[:300] or None, "seconds": int(secs) if secs.isdigit() else None,
            "alembic": v.get("alembic", "")[:32] or None, "tables": tables,
            "timescaledb": v.get("timescaledb", "")[:20] or None, "postgresql": v.get("postgresql", "")[:20] or None,
            # pg_restore liep deze keer: dan staat wat het schreef in backuptest.log.
            "log": v.get("log") == "1"}


def restore_state(found: dict | None, prev: dict, now: datetime, docker: bool = False) -> dict:
    """Wat de zelfcontrole van de test bijhoudt: het laatste resultaat, wanneer de test laatst lukte, en sinds wanneer
    er nog geen is (voor de waarschuwing na RESTORE_STALE). docker: daar start de worker de test, en is de opdracht om
    hem nu te doen een andere (restore_run)."""
    if found is None:
        return {"status": None, "last_ok": prev.get("last_ok"),
                "missing_since": prev.get("missing_since") or now.isoformat(), "docker": docker}
    return {**found, "docker": docker, "last_ok": found["at"] if found["status"] == "ok" else prev.get("last_ok")}


def restore_run(r: dict) -> str:
    return RESTORE_RUN_DOCKER if r.get("docker") else RESTORE_RUN


def key_sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


# --- database en schijf ---------------------------------------------------------------------------------------

async def db_versions(db: AsyncSession) -> dict:
    """Versies van PostgreSQL en TimescaleDB (die van de extensie in deze database), voor LEESMIJ.txt."""
    if db.bind.dialect.name != "postgresql":
        return {}
    pg = (await db.execute(text("SELECT current_setting('server_version')"))).scalar() or ""
    ts = (await db.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'"))).scalar()
    return {"postgresql": pg.split(" ")[0] or None, "timescaledb": ts}


async def db_size(db: AsyncSession) -> dict:
    if db.bind.dialect.name != "postgresql":
        return {"total": None, "tables": []}
    total = (await db.execute(text("SELECT pg_database_size(current_database())"))).scalar()
    rows = (await db.execute(text(
        "SELECT c.relname, pg_total_relation_size(c.oid) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')"))).all()
    tables = dict(rows)
    try:
        async with db.begin_nested():
            tables.update((await db.execute(text(
                "SELECT hypertable_name, hypertable_size(format('%I.%I', hypertable_schema, hypertable_name)::regclass) "
                "FROM timescaledb_information.hypertables"))).all())
    except SQLAlchemyError:  # geen TimescaleDB: dan alleen de gewone tabellen
        pass
    top = sorted(({"name": k, "size": v} for k, v in tables.items() if v), key=lambda t: -t["size"])[:10]
    return {"total": total, "tables": top}


def disk(path: Path) -> dict | None:
    try:
        u = shutil.disk_usage(path)
    except OSError:
        return None
    return {"path": str(path), "total": u.total, "used": u.used, "free": u.free, "pct": round(u.used * 100 / u.total, 1)}


def measure_disks(backup_dir: Path) -> list[dict]:
    """De schijf van de container en die van de back-ups (meestal dezelfde: dan één keer)."""
    disks = [d for d in (disk(Path("/")), disk(backup_dir) if backup_dir.exists() else None) if d]
    return list({d["total"]: d for d in disks}.values())


def disk_level(pct: float) -> str | None:
    return "err" if pct >= DISK_ERR else "warn" if pct >= DISK_WARN else None


def disk_alert(value: dict) -> str | None:
    """Ernst van de schijf uit de toestand van de zelfcontrole (vroeger True/False, True was vanaf 90%)."""
    a = (value.get("alerts") or {}).get("disk")
    return "err" if a is True else a or None


# --- versleutelde sleutel -------------------------------------------------------------------------------------

def _kdf(salt: bytes, n: int) -> Scrypt:
    return Scrypt(salt=salt, length=32, n=n, r=8, p=1)


def encrypt_key(secret: bytes, passphrase: str, n: int = 2 ** 15) -> dict:
    salt, nonce = os.urandom(16), os.urandom(12)
    key = _kdf(salt, n).derive(passphrase.encode())
    ct = AESGCM(key).encrypt(nonce, secret, b"homepage-secret-key")
    b = lambda x: base64.b64encode(x).decode()
    return {"v": 1, "kdf": "scrypt", "n": n, "r": 8, "p": 1, "salt": b(salt), "nonce": b(nonce), "ct": b(ct)}


def decrypt_key(blob: dict, passphrase: str) -> bytes:
    d = lambda k: base64.b64decode(blob[k])
    key = _kdf(d("salt"), int(blob["n"])).derive(passphrase.encode())
    return AESGCM(key).decrypt(d("nonce"), d("ct"), b"homepage-secret-key")


# --- kopie buiten de container --------------------------------------------------------------------------------

# De stappen voor TimescaleDB, rond pg_restore: de extensie in de versie van de kopie (en welke er hier klaarstaan).
TS_VOOR = """  # {uitleg} Welke versies hier klaarstaan:
  runuser -u postgres -- psql -X -c "SELECT version FROM pg_available_extension_versions WHERE name = 'timescaledb'"
{pakket}  runuser -u postgres -- psql -X -d homepage -c "CREATE EXTENSION timescaledb VERSION '{ts}'" -c "SELECT timescaledb_pre_restore()"
"""
TS_NA = """  runuser -u postgres -- psql -X -d homepage -c "SELECT timescaledb_post_restore()"
"""


def readme(versions: dict) -> str:
    """LEESMIJ.txt in de standaardtaal van de installatie (app/i18n.py)."""
    from ..i18n import tr
    return tr(_readme(versions))


def _readme(versions: dict) -> str:
    """LEESMIJ.txt bij de kopie buiten de container, met de versies van PostgreSQL en TimescaleDB erin: een dump met
    TimescaleDB zet je terug met dezelfde versie van de extensie, en net die weet je niet meer als de container weg is.
    Dezelfde opdrachten als in homepage-terugzetten (deploy/terugzetten.sh), plus de migraties van install.sh: de code
    op een nieuwe container is meestal nieuwer dan de kopie."""
    pg, ts = versions.get("postgresql"), versions.get("timescaledb")
    if not pg:
        return README.format(keep=OFFSITE_KEEP_DAYS, versions="versies van PostgreSQL en TimescaleDB onbekend",
                             ts_voor=TS_VOOR.format(
                                 uitleg="Heeft de kopie TimescaleDB nodig (homepage-dumpinfo /pad/naar/homepage-JJJJ-"
                                        "MM-DD.dump zegt dan timescaledb),\n  # dan in dezelfde versie als bij de "
                                        "back-up; anders de regels met timescaledb overslaan.",
                                 pakket="", ts="<versie>"),
                             ts_na=TS_NA)
    if not ts:
        return README.format(keep=OFFSITE_KEEP_DAYS, versions=f"PostgreSQL {pg}, zonder TimescaleDB", ts_voor="",
                             ts_na="")
    major = pg.split(".")[0]
    return README.format(
        keep=OFFSITE_KEEP_DAYS, versions=f"PostgreSQL {pg} met TimescaleDB {ts}",
        ts_voor=TS_VOOR.format(
            uitleg=f"TimescaleDB in dezelfde versie als bij de back-up, {ts}.",
            pakket=f"  # Staat {ts} er niet bij: apt install timescaledb-2-{ts}-postgresql-{major} (draait hier een "
                   f"andere versie van\n  # PostgreSQL, zie pg_lsclusters, dan die in plaats van {major}). Elke versie "
                   f"van TimescaleDB werkt maar met een paar\n  # versies van PostgreSQL: neem bij voorkeur ook "
                   f"PostgreSQL {major}.\n",
            ts=ts),
        ts_na=TS_NA)


def _sha256(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _sum_file(dump: Path) -> Path:
    return dump.with_name(dump.name + ".sha256")


def _read_sum(dump: Path) -> str | None:
    """De controlesom die de back-up zelf naast de dump zette (deploy/homepage-backup.sh), of None."""
    try:
        got = _sum_file(dump).read_text().split()
    except (OSError, UnicodeDecodeError):
        return None
    return got[0] if got and len(got[0]) == 64 else None


def _same_disk(src: Path, dst: Path) -> bool:
    """Staat de map voor de kopie op hetzelfde bestandssysteem als de back-ups zelf? Dan is er niets gekoppeld."""
    return src.is_dir() and src.stat().st_dev == dst.stat().st_dev


def settings_text() -> str:
    """De eigen instellingen (HOMEPAGE_*) voor in de kopie. Alleen de waarden van bekende instellingen zonder geheim:
    het adres van de database kan een wachtwoord bevatten, en van een onbekende naam weten we het niet."""
    known = {f"HOMEPAGE_{k.upper()}" for k in type(get_settings()).model_fields} - {"HOMEPAGE_DATABASE_URL"}
    lines = ["# /etc/homepage/homepage.env"]
    for k, v in sorted(os.environ.items()):
        if k.startswith("HOMEPAGE_"):
            safe = k in known and not re.search(r"://[^/\s]*@", v)  # een adres met een wachtwoord erin
            lines.append(f"{k}={shlex.quote(v)}" if safe else f"# {k}=***")
    return "\n".join(lines) + "\n"


def _write_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text() == content:
        return False
    path.write_text(content)
    return True


def _copy_dump(src: Path, target: Path) -> str:
    """Eén dump kopiëren en nalezen wat er staat. Geeft de controlesom terug; OSError als er iets niet klopt."""
    want = _sha256(src)
    if (expected := _read_sum(src)) and expected != want:
        raise OSError(f"{src.name} is veranderd sinds de back-up gemaakt werd (de controlesom klopt niet): niet gekopieerd")
    tmp = target.with_name(f".{target.name}.part")
    shutil.copyfile(src, tmp)
    with open(tmp, "rb") as f:  # naar de share zelf, niet alleen in het geheugen
        os.fsync(f.fileno())
    if _sha256(tmp) != want:
        tmp.unlink(missing_ok=True)
        raise OSError(f"de kopie van {src.name} verschilt van het origineel")
    # Bugaudit 22/12 (L5): de tijd van de dump meenemen. list_dumps sorteert erop; zonder dit toonde de kopie de
    # oudste dump als nieuwste. Alleen de tijden (geen copystat): een NAS-share laat chmod vaak niet toe.
    st = src.stat()
    with contextlib.suppress(OSError):
        os.utime(tmp, ns=(st.st_atime_ns, st.st_mtime_ns))
    os.replace(tmp, target)
    _sum_file(target).write_text(f"{want}  {target.name}\n")
    return want


def offsite_copy(src: Path, dst: Path, key_blob: dict | None, now: datetime, versions: dict | None = None,
                 sums: dict | None = None, skip: str | None = None) -> dict:
    """Nieuwste dumps en de versleutelde sleutel naar dst kopiëren. Gooit OSError als het niet lukt.
    sums: wat de vorige ronde nakeek ({naam: {sha, at (nagekeken), dump (tijd van de dump)}}); een kopie die er al
    staat, wordt een keer per dag opnieuw gelezen. skip: een dump die niet te lezen is, kopiëren we niet."""
    if not dst.is_dir():
        raise OSError(f"map {dst} bestaat niet (koppel er een NAS-share, PBS-opslag of USB-schijf aan)")
    if _same_disk(src, dst):
        raise OSError(f"{dst} staat op dezelfde schijf als de back-ups zelf: er is geen NAS-share, PBS-opslag of "
                      "USB-schijf aan gekoppeld (of de koppeling viel weg). Niets gekopieerd")
    if not os.access(dst, os.W_OK):
        raise OSError(f"geen schrijfrechten op {dst} voor gebruiker homepage")
    copied, checked, failed = [], {}, None
    for d in list_dumps(src)[:3]:
        name, target = d["name"], dst / d["name"]
        if name == skip:
            continue
        seen = (sums or {}).get(name) or {}
        if target.exists() and target.stat().st_size == d["size"] and seen.get("dump") == d["at"]:
            if now - datetime.fromisoformat(seen["at"]) < OFFSITE_RECHECK:
                checked[name] = seen
                continue
            if _sha256(target) == seen["sha"]:
                checked[name] = {**seen, "at": now.isoformat()}
                continue
        try:
            checked[name] = {"sha": _copy_dump(src / name, target), "at": now.isoformat(), "dump": d["at"]}
        except OSError as e:
            failed = failed or e  # de andere dumps en de sleutel gaan nog mee
            continue
        copied.append(name)
    if key_blob and _write_changed(dst / "secret.key.enc", json.dumps(key_blob, indent=1)):
        copied.append("secret.key.enc")
    _write_changed(dst / "LEESMIJ.txt", readme(versions or {}))
    _write_changed(dst / "instellingen.env", settings_text())
    for d in list_dumps(dst)[1:]:
        if now - datetime.fromisoformat(d["at"]) > timedelta(days=OFFSITE_KEEP_DAYS):
            (dst / d["name"]).unlink(missing_ok=True)
            _sum_file(dst / d["name"]).unlink(missing_ok=True)
    there = list_dumps(dst)
    return {"copied": copied, "latest": there[0] if there else None, "count": len(there), "sums": checked,
            "key": (dst / "secret.key.enc").exists(), "failed": str(failed)[:300] if failed else None}


async def _key_stale(db: AsyncSession, key: dict, path: Path) -> bool:
    """Hoort de versleutelde sleutel nog bij secret.key? Bij het instellen van de wachtzin komt de sha256 van
    secret.key ernaast (routers/health.py); verandert secret.key daarna, dan is de kopie buiten de container oud."""
    now_sha = key_sha256(path)
    if now_sha is None:
        return False
    if key.get("sha256"):
        return key["sha256"] != now_sha
    # Ingesteld voor deze controle bestond: de sleutel van nu aannemen (secret.key verandert zo goed als nooit). Met een
    # slot op de rij, en alleen als de wachtzin intussen niet opnieuw ingesteld werd: die nieuwe blijft dan staan.
    row = await db.get(AppState, KEY_STATE, with_for_update=True, populate_existing=True)
    if row and (row.value or {}).get("at") == key.get("at") and not (row.value or {}).get("sha256"):
        row.value = {**row.value, "sha256": now_sha}
    return False


# --- alles samen ----------------------------------------------------------------------------------------------

# Naast de pools van API, worker en syslog: psql, pg_dump, terugzetten.sh en een migratie moeten er nog bij kunnen.
CONN_MARGIN = 10
CONN_BUSY = 0.8


async def db_connections(db: AsyncSession) -> dict | None:
    """Laat PostgreSQL genoeg verbindingen toe voor wat het dashboard kan openen (verbeterplan ronde 3, stap 2)?
    Te weinig geeft bij drukte "too many clients": valse down-meldingen, en zelfherstel kan een gezonde service
    herstarten. {max, reserved, need, used, level, why}; None zonder PostgreSQL of als het niet te lezen is."""
    from ..db import pool_max

    if db.bind.dialect.name != "postgresql":
        return None
    try:
        mx = int((await db.execute(text("SELECT current_setting('max_connections')"))).scalar() or 0)
        reserved = int((await db.execute(text("SELECT current_setting('superuser_reserved_connections')"))).scalar() or 0)
        used = int((await db.execute(text("SELECT count(*) FROM pg_stat_activity WHERE backend_type = 'client backend'")))
                   .scalar() or 0)
    except Exception:  # noqa: BLE001 - zonder rechten op pg_settings: niets zeggen
        return None
    # Op een cluster draaien API en syslog op elke node, en de worker op één (databaseonderzoek DB-13).
    st = await db.get(AppState, nodesleutel.KEY)
    nodes = max(1, len(nodesleutel.levende(st.value if st else None, datetime.now(timezone.utc))))
    need = nodes * (pool_max("api") + pool_max("syslog")) + pool_max("worker") + CONN_MARGIN
    room = mx - reserved
    level, why = None, None
    if room < need:
        level = "warn"
        why = (f"PostgreSQL laat {room} verbindingen toe (max_connections {mx}, waarvan {reserved} voor de beheerder), "
               f"het dashboard kan er tot {need - CONN_MARGIN} openen, plus {CONN_MARGIN} marge voor psql en back-ups. "
               f"Zet max_connections op minstens {need + reserved} in postgresql.conf en herstart PostgreSQL, of "
               "verklein HOMEPAGE_DB_POOL_WORKER en HOMEPAGE_DB_POOL_API.")
        if nodes > 1:
            why += f"\nGeteld voor {nodes} nodes: elk een API en syslog, en samen één worker."
    elif used >= room * CONN_BUSY:
        level = "warn"
        why = (f"Er zijn nu {used} van de {room} verbindingen in gebruik. Draait er nog iets anders op deze database, "
               "of meer dan één dashboard (ClusterForge-nodes), zet max_connections dan hoger.")
    return {"max": mx, "reserved": reserved, "need": need, "used": used, "nodes": nodes, "level": level,
            "why": why}


def cluster_dumps(nodes: dict, now: datetime) -> list[dict]:
    """Op een cluster: de nieuwste dump van elke levende node, de nieuwste eerst. Leeg bij één node."""
    live = nodesleutel.levende(nodes, now)
    if len(live) < 2:
        return []
    found = [{"node": h, "name": v["backup"]["name"], "at": v["backup"]["at"]} for h, v in live.items()
             if isinstance(v.get("backup"), dict)]
    return sorted(found, key=lambda d: d["at"], reverse=True)


async def run_selfcheck(db: AsyncSession, offsite_on: bool) -> dict:
    s = get_settings()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    state = await db.get(AppState, STATE_KEY)
    prev = state.value if state else {}
    ks = await db.get(AppState, KEY_STATE) if offsite_on else None
    key = dict(ks.value or {}) if ks else {}
    ts_jobs = await tsjobs.problems(db)
    guard = await db.get(AppState, GUARD_KEY)
    hourly = await rollup.lag(db, now)
    conns = await db_connections(db)
    st_nodes = await db.get(AppState, nodesleutel.KEY)
    nodes = dict(st_nodes.value) if st_nodes else {}
    cluster = len(nodesleutel.levende(nodes, now)) > 1
    elsewhere = cluster_dumps(nodes, now)
    versions = await db_versions(db) if offsite_on else {}
    # Alles gelezen: geen transactie open tijdens het nakijken en kopiëren van de dumps (kan minuten duren). Tot de
    # kopie hieronder dus niets meer lezen: dat opent een nieuwe transactie die tijdens de kopie blijft openstaan.
    await db.commit()
    dumps = list_dumps(s.backup_dir)
    latest = dumps[0] if dumps else None
    verified = prev.get("verified") or {}
    # full: ook de gegevens gelezen (tot 23/12 alleen de inhoudstafel).
    if latest and (any(verified.get(k) != latest[k] for k in ("name", "size", "at")) or not verified.get("full")):
        ok, why = await verify_dump(s.backup_dir / latest["name"])
        verified = {**latest, "ok": ok, "why": why, "full": True}
        if ok is False:
            notify(db, "Back-up van LabBeacon is onleesbaar", f"{latest['name']}: {why}", level="err",
                   source="homepage")
    # Een verse installatie heeft nog geen dump tot de eerste nacht: pas melden als er na BACKUP_STALE sinds de eerste
    # zelfcontrole nog geen is (testronde 22/12: "Geen recente back-up" op een installatie van tien minuten).
    # Een bestaande installatie (al een eerdere zelfcontrole, maar van voor dit veld) telt als oud genoeg.
    first = (datetime.fromisoformat(prev["first_seen"]) if prev.get("first_seen")
             else now - BACKUP_STALE - timedelta(seconds=1) if prev else now)
    # Databaseonderzoek DB-09: op een cluster telt de nieuwste dump van alle nodes, niet alleen die van de node waar de
    # worker nu draait. last_backup blijft in de database staan, ook als die node weg is.
    newest = max((d for d in (latest and {"node": nodesleutel.node_name(), "name": latest["name"], "at": latest["at"]},
                              *elsewhere, prev.get("last_backup") if cluster else None) if d), key=lambda d: d["at"], default=None)
    stale = (now - first > BACKUP_STALE) if newest is None else now - datetime.fromisoformat(newest["at"]) > BACKUP_STALE
    alerts = dict(prev.get("alerts") or {})
    if stale and not alerts.get("stale"):
        notify(db, "Geen recente back-up van LabBeacon",
               (f"Laatste: {newest['name']} op {newest['node']}" if newest and cluster else
                f"Laatste: {newest['name']}" if newest else f"Geen enkele dump in {s.backup_dir}") +
               ("\nHet dashboard maakt op een cluster zelf geen back-up: zie docs/clusterforge.md, Back-up van de database."
                if cluster else
                "\nKijk na: systemctl status homepage-backup.timer homepage-backup.service"), level="err",
               source="homepage")
    alerts["stale"] = stale
    # Melden alleen als de instelling te krap is (blijft zo tot je ze aanpast); druk op een moment staat in Aandacht.
    c = conns or {}
    conn_why = c.get("why") if c and c["max"] - c["reserved"] < c["need"] else None
    if conn_why and not alerts.get("connections"):
        notify(db, "PostgreSQL laat te weinig verbindingen toe", conn_why, level="warn", source="homepage")
    alerts["connections"] = bool(conn_why)

    if ts_jobs and not alerts.get("ts_jobs"):
        notify(db, "TimescaleDB ruimt niet meer op", f"{tsjobs.describe(ts_jobs)}\n{TS_JOBS}", level="warn", source="homepage")
    alerts["ts_jobs"] = bool(ts_jobs)

    # De maandelijkse test van de back-up: één melding per mislukte test.
    restore = restore_state(read_restore(s.backup_dir), prev.get("restore") or {}, now,
                            docker=s.beheerd_door.strip().lower() == "docker")
    if restore["status"] == "fout" and alerts.get("restore") != restore["at"]:
        notify(db, "Back-up van LabBeacon lukt niet terug te zetten",
               f"{restore['dump'] or 'De nieuwste dump'}: {restore['why'] or 'onbekende fout'}\n" +
               (f"Wat pg_restore schreef: {s.backup_dir / RESTORE_LOG}. " if restore.get("log") else "") +
               f"Opnieuw proberen: {restore_run(restore)}",
               level="err", source="homepage")
        alerts["restore"] = restore["at"]
    elif restore["status"] == "ok" and alerts.get("restore"):
        event(db, "gezondheid", "Terugzetten van de back-up van LabBeacon lukt weer", level="ok")
        alerts["restore"] = None

    disks = measure_disks(s.backup_dir)
    d = max(disks, key=lambda d: d["pct"], default=None)
    level = disk_level(d["pct"]) if d else None
    was = disk_alert({"alerts": alerts})
    # Eén melding per keer dat de schijf volloopt, en nog één als het van oranje naar rood gaat. Tussen 75 en 90%
    # meldt de schijfbewaker het al als hij aan het opruimen is (met wat hij opruimde en wat de schijf vult).
    told = level == "warn" and bool(guard and (guard.value or {}).get("since"))
    if level and (was is None or (level, was) == ("err", "warn")) and not told:
        body = f"{d['path']}: nog {d['free'] // 2**20} MB vrij"
        if level == "err":
            body += "\n" + DISK_FULL
        notify(db, f"Schijf van LabBeacon is {d['pct']:.0f}% vol", body, level=level, source="homepage")
    alerts["disk"] = level

    offsite = {"enabled": offsite_on, "dir": str(s.offsite_dir), "error": None}
    if offsite_on:
        blob = key.get("blob")
        try:
            offsite.update(await asyncio.to_thread(
                offsite_copy, s.backup_dir, s.offsite_dir, blob, now, versions,
                sums=(prev.get("offsite") or {}).get("sums"),
                skip=verified.get("name") if verified.get("ok") is False else None))
            offsite["at"] = now.isoformat() if not offsite["failed"] else (prev.get("offsite") or {}).get("at")
            if not blob:
                offsite["error"] = "sleutel nog niet meegekopieerd: stel een wachtzin in"
        except OSError as e:
            offsite["error"] = str(e)[:300]
            offsite["at"] = (prev.get("offsite") or {}).get("at")
            offsite["sums"] = (prev.get("offsite") or {}).get("sums")
        if offsite.get("failed"):
            offsite["error"] = offsite["failed"]
        err = offsite["error"] if offsite.get("count") is None or offsite.get("failed") else None
        if err and alerts.get("offsite") != err:
            notify(db, "Kopie van de back-up buiten de container mislukt", err, level="warn", source="homepage")
        elif not err and alerts.get("offsite"):
            event(db, "gezondheid", "Kopie van de back-up buiten de container lukt weer", level="ok")
        alerts["offsite"] = err
        offsite["key_stale"] = bool(blob) and await _key_stale(db, key, s.secret_key_file)
        if offsite["key_stale"] and not alerts.get("offsite_key"):
            notify(db, "Sleutel in de kopie buiten de container is verouderd", KEY_STALE, level="warn",
                   source="homepage")
        alerts["offsite_key"] = offsite["key_stale"]

    value = {"checked_at": now.isoformat(), "backups": dumps[:14], "backup_dir": str(s.backup_dir),
             "ts_jobs": ts_jobs,
             "verified": verified, "stale": stale, "restore": restore, "db": await db_size(db), "disks": disks,
             "offsite": offsite, "rollup": hourly, "connections": conns, "alerts": alerts,
             "first_seen": first.isoformat(), "last_backup": newest, "cluster": cluster, "cluster_backups": elsewhere}
    if state:
        state.value = value
    else:
        db.add(AppState(key=STATE_KEY, value=value))
    return value


def _main(argv: list[str]) -> int:
    import getpass

    if len(argv) != 2 or argv[0] != "decrypt":
        print("gebruik: python -m app.health.selfcheck decrypt secret.key.enc > secret.key", file=sys.stderr)
        return 2
    blob = json.loads(Path(argv[1]).read_text())
    try:
        sys.stdout.write(decrypt_key(blob, getpass.getpass("wachtzin: ")).decode())
    except Exception:  # noqa: BLE001 - commando voor de beheerder: elke fout is "lukt niet"
        print("Verkeerde wachtzin of beschadigd bestand.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
