"""Wat er op een machine gepland staat, in één SSH-ronde.

PROBE draait als root (of via sudo -n) met `sh -s` en drukt blokken af die met "@@" beginnen: crontabs,
/etc/cron.d, systemd-timers met hun laatste run, de cronlog van het laatste etmaal, runs van de wrapper
(hp-cron) en op een Proxmox- of PBS-machine ook de back-up-, replicatie-, sync-, verify-, prune- en
GC-jobs met hun taken. Op een Proxmox-node gaat hetzelfde script ook in elke draaiende container.
parse() maakt daar jobs en runs van; links.py zoekt daarna waar elke job aan komt.
"""

import base64
import hashlib
import json
import logging
import re
import shlex
from datetime import datetime, timezone

from . import links
from .schedule import BadSchedule, parse_calendar, parse_cron, parse_duration

log = logging.getLogger("homepage.cron")
WRAPPER = "/usr/local/bin/hp-cron"
LOG_HOURS = 26

PROBE = r"""
q() { sed 's/^/:/'; }
tz=$(cat /etc/timezone 2>/dev/null | head -1)
[ -z "$tz" ] && tz=$(readlink /etc/localtime 2>/dev/null | sed 's#.*/zoneinfo/##')
[ -z "$tz" ] && command -v timedatectl >/dev/null 2>&1 && tz=$(timedatectl show -p Timezone --value 2>/dev/null </dev/null)
echo "@@META $(hostname 2>/dev/null) ${tz:-UTC} $(date +%s)"
for f in /etc/crontab /etc/cron.d/* /etc/anacrontab; do
  [ -f "$f" ] || continue
  echo "@@FILE $f"; cat "$f" 2>/dev/null | q
done
for f in /var/spool/cron/crontabs/* /var/spool/cron/* /etc/crontabs/*; do
  [ -f "$f" ] || continue
  echo "@@USER $(basename "$f") $f"; cat "$f" 2>/dev/null | q
done
for d in /etc/cron.hourly /etc/cron.daily /etc/cron.weekly /etc/cron.monthly /etc/periodic/15min /etc/periodic/hourly /etc/periodic/daily /etc/periodic/weekly /etc/periodic/monthly; do
  [ -d "$d" ] || continue
  echo "@@PERIODIC $d $(ls -1 "$d" 2>/dev/null | grep -v '^\.' | tr '\n' ' ')"
done
if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
  TS=--timestamp=unix
  systemctl show $TS -p Id init.scope >/dev/null 2>&1 </dev/null || TS=
  for t in $(systemctl list-units --type=timer --all --no-legend --plain 2>/dev/null </dev/null | awk '{print $1}'); do
    u=$(systemctl show -p Unit --value "$t" 2>/dev/null </dev/null)
    echo "@@TIMER $t $u"
    systemctl show $TS -p Description,TimersCalendar,TimersMonotonic,NextElapseUSecRealtime,LastTriggerUSec,ActiveState,UnitFileState "$t" 2>/dev/null </dev/null
    systemctl show $TS -p ExecStart,Result,ExecMainStatus,ExecMainStartTimestamp,ExecMainExitTimestamp,User,InvocationID,FragmentPath "$u" 2>/dev/null </dev/null | sed 's/^/U./'
    case "$u" in apt-daily*|e2scrub*|fstrim*|logrotate*|man-db*|systemd-*|dpkg-db-backup*|phpsessionclean*|motd-news*|plocate*|mlocate*|sysstat*|fwupd*|snapd*|ua-*|update-notifier*) continue;; esac
    inv=$(systemctl show -p InvocationID --value "$u" 2>/dev/null </dev/null)
    if [ -n "$inv" ] && command -v journalctl >/dev/null 2>&1; then
      echo "@@OUT $u"; journalctl -q --no-pager _SYSTEMD_INVOCATION_ID="$inv" -o cat -n 40 2>/dev/null </dev/null | q
    fi
  done
fi
if command -v journalctl >/dev/null 2>&1; then
  echo "@@CRONLOG"
  journalctl -q --no-pager -t CRON -t cron -t crond -t CROND --since "-{HOURS}h" -o short-unix 2>/dev/null </dev/null | grep -F ' CMD (' | tail -n 4000 | q
  echo "@@WRAPLOG"
  # JSON with _UID (set by journald, not by the sender): a run counts only if it was logged by the job's own user.
  { journalctl -q --no-pager -t hp-cron --since "-{HOURS}h" -o json --output-fields=MESSAGE,_UID 2>/dev/null </dev/null ||
    journalctl -q --no-pager -t hp-cron --since "-{HOURS}h" -o json 2>/dev/null </dev/null; } | grep -F '@@RUN ' | tail -n 2000 | q
  echo "@@UIDS"; getent passwd 2>/dev/null | cut -d: -f1,3 | q
fi
if command -v pvesh >/dev/null 2>&1; then
  n=$(hostname -s 2>/dev/null || hostname)
  echo "@@PVE $n"
  for p in "backup /cluster/backup" "replication /cluster/replication" "storage /storage" "status /cluster/status" "resources /cluster/resources --type vm" "repstatus /nodes/$n/replication" "tasks /nodes/$n/tasks --typefilter vzdump --limit 60"; do
    set -- $p; k=$1; shift
    echo "@@J $k"; timeout 30 pvesh get "$@" --output-format json 2>/dev/null </dev/null | q
  done
fi
if command -v proxmox-backup-manager >/dev/null 2>&1; then
  echo "@@PBS $(hostname -s 2>/dev/null || hostname)"
  for k in sync-job verify-job prune-job datastore remote; do
    echo "@@J pbs-$k"; timeout 30 proxmox-backup-manager $k list --output-format json 2>/dev/null </dev/null | q
  done
  echo "@@J pbs-tasks"; timeout 30 proxmox-backup-manager task list --all --limit 300 --output-format json 2>/dev/null </dev/null | q
fi
""".replace("{HOURS}", str(LOG_HOURS))


def script(skip_cts: set[int], containers: bool = True) -> str:
    """Het script voor een machine; op een Proxmox-node ook in elke draaiende container (behalve die we al
    rechtstreeks via SSH scannen)."""
    from .wrap import upgrade_script  # wrap importeert probe
    p = shlex.quote(upgrade_script() + "\n" + PROBE)
    # Every line a machine prints gets "|" in front (the parser only takes markers from lines without it), so the
    # output of a machine, or of a container, can never start a part of its own (security review HP-01).
    out = f"P={p}\necho '@@HOST'\nsh -c \"$P\" </dev/null | sed 's/^/|/'\n"
    if containers:
        skip = " " + " ".join(str(i) for i in sorted(skip_cts)) + " "
        out += (
            f"SKIP='{skip}'\n"
            "if command -v pct >/dev/null 2>&1; then\n"
            "  for id in $(pct list 2>/dev/null </dev/null | awk 'NR>1 && $2==\"running\" {print $1}'); do\n"
            "    case \"$SKIP\" in *\" $id \"*) continue;; esac\n"
            "    echo \"@@CT $id $(pct config \"$id\" 2>/dev/null </dev/null | sed -n 's/^hostname: //p' | tr -cd 'A-Za-z0-9.-' | head -c 63)\"\n"
            "    timeout 90 pct exec \"$id\" -- sh -c \"$P\" 2>/dev/null </dev/null | sed 's/^/|/'\n"
            "  done\n"
            "fi\n"
        )
    return out


CT_LINE = re.compile(r"@@CT (\d{1,9}) ?([A-Za-z0-9.-]{0,63})")


def split_machines(text: str) -> list[tuple[str, str | None, str]]:
    """("host", None, uitvoer) en ("ct", "105 web", uitvoer).

    Markers komen alleen van de host-shell zelf: alles wat een machine afdrukt, begint met "|" (script()). Eén
    hostdeel, en het komt eerst; elke container hoogstens één keer. Alleen op "\n" splitsen: splitlines() breekt ook
    op "\r" en andere tekens waar sed geen "|" voor zet."""
    parts: list[tuple[str, str | None, list[str]]] = []
    seen: set[str] = set()
    for line in text.split("\n"):
        if line.startswith("|"):
            if parts:
                parts[-1][2].append(line[1:])
        elif line == "@@HOST" and not parts:
            parts.append(("host", None, []))
        elif parts and (m := CT_LINE.fullmatch(line)) and m[1] not in seen:
            seen.add(m[1])
            parts.append(("ct", f"{m[1]} {m[2]}".strip(), []))
    return [(k, n, "\n".join(lines)) for k, n, lines in parts]


def _blocks(text: str) -> list[tuple[str, str, list[str]]]:
    """Blokken "@@TAG rest" met hun regels. Doorgegeven inhoud (bestanden, journal, JSON) begint met ":" (PROBE),
    zodat ze nooit als marker kan tellen; die ":" gaat er hier af."""
    out: list[tuple[str, str, list[str]]] = []
    for line in text.split("\n"):
        if line.startswith(":"):
            if out:
                out[-1][2].append(line[1:])
        elif line.startswith("@@"):
            tag, _, rest = line[2:].partition(" ")
            out.append((tag, rest, []))
        elif out:
            out[-1][2].append(line)
    return out


# --- Waarden van een machine -------------------------------------------------------
# Een machine kan om het even wat afdrukken. Wat geen bruikbaar getal, tijdstip of JSON is, telt als "niet gezegd":
# één kapotte regel mag de scan van de andere taken en machines niet tegenhouden.

INT_MAX = 2**31 - 1  # INTEGER in PostgreSQL
_TS_MAX = 4102444800  # 2100
ERRORS = (ValueError, TypeError, OverflowError, OSError, AttributeError, KeyError, IndexError, RecursionError)
_UNSTORABLE = re.compile("[\x00\ud800-\udfff]")  # NUL en losse surrogaten kan PostgreSQL niet bewaren


def _int(v, lo: int = -INT_MAX - 1, hi: int = INT_MAX) -> int | None:
    try:
        n = int(v)
    except (ValueError, TypeError, OverflowError):
        return None
    return n if lo <= n <= hi else None


def _when(v) -> datetime | None:
    """Unix-tijd (getal of tekst) → datetime, of None als dat geen tijdstip tussen 1970 en 2100 is."""
    try:
        n = float(v)
    except (ValueError, TypeError, OverflowError):
        return None
    return datetime.fromtimestamp(n, timezone.utc) if 0 < n < _TS_MAX else None


def _storable(o):
    """Tekst zonder tekens die de database weigert, ook diep in een lijst of dict."""
    if isinstance(o, str):
        return _UNSTORABLE.sub("\ufffd", o)
    if isinstance(o, dict):
        return {_storable(k): _storable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return type(o)(_storable(v) for v in o)
    return o


def _each(items, what: str, fn) -> list:
    """fn op elk item; een item waar fn op vastloopt, valt weg (met een regel in de log)."""
    out = []
    for item in items:
        try:
            r = fn(item)
        except ERRORS as e:
            log.warning("cronscan: %s overgeslagen (%s)", what, type(e).__name__)
            continue
        if r is not None:
            out.append(r)
    return out


def h(*parts: str) -> str:
    return hashlib.sha1("\x1f".join(parts).encode(), usedforsecurity=False).hexdigest()[:16]


def wid_for(key: str) -> str:
    return hashlib.sha1(key.encode(), usedforsecurity=False).hexdigest()[:10]


# --- Cronregels -------------------------------------------------------------------

_ENV = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*=")
SYSTEM_CROND = {"e2scrub_all", "php", "sysstat", "popularity-contest", "anacron", "mdadm", "zfsutils-linux",
                "john", ".placeholder", "pveupdate", "vzdump", "debian-sa1", "mailman", "ntpdate", "certbot",
                "proxmox-backup-daily-update", "pve-daily-update"}
_WRAPPED = re.compile(r"^" + re.escape(WRAPPER) + r" ([0-9a-f]{6,16}) '(.*)'$", re.S)


def unwrap(command: str) -> tuple[str, str | None]:
    """"/usr/local/bin/hp-cron abc123 'echo it'\''s'" → ("echo it's", "abc123")."""
    m = _WRAPPED.match(command.strip())
    if not m:
        return command, None
    return m.group(2).replace("'\\''", "'"), m.group(1)


def wrap(command: str, wid: str) -> str:
    return f"{WRAPPER} {wid} '" + command.replace("'", "'\\''") + "'"


def cron_lines(text: str, with_user: bool) -> list[dict]:
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or _ENV.match(s):
            continue
        parts = s.split(None, 1 + (1 if with_user else 0)) if s.startswith("@") else s.split(None, 5 + (1 if with_user else 0))
        need = (2 if s.startswith("@") else 6) + (1 if with_user else 0)
        if len(parts) < need:
            continue
        if s.startswith("@"):
            sched, rest = parts[0], parts[1:]
        else:
            sched, rest = " ".join(parts[:5]), parts[5:]
        user = rest[0] if with_user else ""
        command = rest[-1]
        out.append({"line": n, "raw": line, "schedule": sched, "user": user, "command": command})
    return out


_SKIP_SEG = re.compile(r"^(cd|test|\[|sleep|export|true|:|source|\.)(\s|$)")


def _cron_name(command: str) -> str:
    c, _ = unwrap(command)
    if m := re.search(r"run-parts\s+(?:--\S+\s+)*(\S+)", c):
        return m.group(1).rstrip("/;").split("/")[-1]
    segs = [x for x in re.split(r"\s*(?:&&|\|\||;)\s*", c) if x.strip()]
    c = next((x for x in segs if not _SKIP_SEG.match(x.strip())), segs[-1] if segs else c)
    c = re.sub(r"\s*(\d?>>?|<|\|).*$", "", c).strip()
    try:
        words = shlex.split(c, posix=True)
    except ValueError:  # een los aanhalingsteken, of een backslash op het einde
        words = c.split()
    words = [w for w in words if not _ENV.match(w) and w not in ("sudo", "nice", "ionice", "timeout", "flock", "-n", "-c")]
    if not words:
        return c[:60]
    exe = words[0].split("/")[-1]
    if exe in ("sh", "bash", "python", "python3", "perl", "php", "node", "ruby"):
        arg = next((w for w in words[1:] if not w.startswith("-")), None)
        if arg:
            exe = arg.split("/")[-1]
    return exe[:60]


def _sched_ok(kind: str, sched: str) -> tuple[str, str]:
    """(sched_type, schedule) en of we hem kunnen uitrekenen."""
    if sched.lower() == "@reboot":
        return "reboot", sched
    try:
        (parse_cron if kind == "cron" else parse_calendar)(sched)
        return kind, sched
    except (BadSchedule, ValueError, OverflowError):
        return "none", sched


# --- systemd ------------------------------------------------------------------------

def _ts(value: str | None) -> datetime | None:
    if not value or value in ("n/a", "0"):
        return None
    v = value.strip()
    if v.startswith("@"):
        return _when(v[1:])
    # Oudere systemd zonder --timestamp=unix: "Sat 2026-10-04 03:00:00 CEST" → als lokale tijd lezen lukt niet
    # betrouwbaar zonder de afkorting; die waarde laten we weg.
    return None


def _exec_cmd(execstart: str) -> str:
    m = re.search(r"argv\[\]=(.*?) ;", execstart or "")
    return (m.group(1) if m else execstart or "").strip()


def _calendar(prop: str) -> list[str]:
    return [m.strip() for m in re.findall(r"OnCalendar=([^;]+?)\s*;", prop or "")]


def _monotonic(prop: str) -> float | None:
    m = re.search(r"On(?:UnitActive|UnitInactive|Boot|Startup)(?:USec|Sec)=([^;]+?)\s*;", prop or "")
    d = parse_duration(m.group(1)) if m else None
    return d if d is not None and 1 <= d <= 10 * 366 * 86400 else None


SYSTEM_TIMER = re.compile(r"^(apt-daily|e2scrub|fstrim|logrotate|man-db|systemd-|dpkg-db-backup|phpsessionclean|"
                          r"motd-news|plocate|mlocate|sysstat|fwupd|snapd|ua-|update-notifier|pve-daily-update|"
                          r"proxmox-backup-daily-update|proxmox-boot|pve-ha|zfs-|certbot|anacron|exim4|"
                          r"apt-listbugs|unattended)")


def _kv(lines: list[str]) -> dict[str, str]:
    out = {}
    for line in lines:
        k, sep, v = line.partition("=")
        if sep:
            out[k] = v
    return out


# --- Parser ---------------------------------------------------------------------------

def _json(lines: list[str]):
    text = "\n".join(lines).strip()
    if not text:
        return None
    try:
        # NaN en Infinity zijn geen JSON, en de database weigert ze.
        return json.loads(text, parse_constant=lambda _: None)
    except (ValueError, RecursionError):
        return None


def _rows(lines: list[str]) -> list[dict]:
    """Een lijst van objecten, zoals pvesh en proxmox-backup-manager ze geven; al de rest telt niet."""
    data = _json(lines)
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []


def parse(text: str, tkey: str, host: bool = False) -> dict:  # noqa: C901
    """Uitvoer van PROBE voor één machine → {"meta", "jobs", "runs", "log_ok", "pve", "pbs"}. host: de uitvoer komt van
    de SSH-host zelf. Alleen die spreekt voor een Proxmox-cluster of een Backup Server; van een container tellen de
    delen PVE en PBS niet mee."""
    meta = {"hostname": "", "tz": "UTC", "now": None}
    jobs: list[dict] = []
    runs: list[dict] = []
    periodic: dict[str, list[str]] = {}
    cronlog: list[tuple[datetime, str, str]] = []
    log_seen = False
    timers: dict[str, dict] = {}
    outs: dict[str, str] = {}
    pve: dict = {}
    pbs: dict = {}
    uids: dict[str, int] = {}
    section = None

    for tag, rest, body in _blocks(text):
        if tag == "META":
            bits = rest.split()
            if bits:
                meta["hostname"] = bits[0]
            if len(bits) > 1:
                meta["tz"] = bits[1]
            if len(bits) > 2:
                meta["now"] = _int(bits[2], 0, _TS_MAX)
        elif tag == "FILE":
            path = rest.strip()
            name = path.split("/")[-1]
            system_file = path.startswith("/etc/cron.d/") and name in SYSTEM_CROND
            if path == "/etc/anacrontab":
                continue
            jobs += _each(cron_lines("\n".join(body), with_user=True), "cronregel",
                          lambda c, path=path, sf=system_file: _cron_job(tkey, path, c, sf))
        elif tag == "USER":
            user, _, path = rest.partition(" ")
            jobs += _each(cron_lines("\n".join(body), with_user=False), "cronregel",
                          lambda c, path=path, user=user: _cron_job(tkey, path.strip(), {**c, "user": user}, False))
        elif tag == "PERIODIC":
            d, _, names = rest.partition(" ")
            periodic[d] = names.split()
        elif tag == "TIMER":
            unit_t, _, unit = rest.partition(" ")
            kv = _kv(body)
            timers[unit_t] = {"unit": unit.strip(), "t": {k: v for k, v in kv.items() if not k.startswith("U.")},
                              "u": {k[2:]: v for k, v in kv.items() if k.startswith("U.")}}
        elif tag == "OUT":
            outs[rest.strip()] = "\n".join(body).strip()
        elif tag == "CRONLOG":
            log_seen = True
            for line in body:
                m = re.match(r"^(\d+(?:\.\d+)?)\s+\S+\s+\S+?:\s+\((\S+)\)\s+CMD\s+\((.*)\)\s*$", line)
                if m and (at := _when(m.group(1))):
                    cronlog.append((at, m.group(2), m.group(3)))
        elif tag == "WRAPLOG":
            # Elke run van de wrapper: een journalregel als JSON met MESSAGE "@@RUN {...}" en _UID (gezet door
            # journald, niet door wie logt). Of de uid klopt met de gebruiker van de job, kijken we hieronder.
            for line in body:
                rec = _json([line])
                msg = rec.get("MESSAGE") if isinstance(rec, dict) else None
                uid = _int(rec.get("_UID"), 0, 2**32) if isinstance(rec, dict) else None
                if not isinstance(msg, str) or not msg.startswith("@@RUN ") or uid is None:
                    continue
                r = _json([msg[6:]])
                if isinstance(r, dict) and r.get("id") and (started := _when(r.get("start"))):
                    runs.append({"wid": str(r["id"]), "uid": uid, "started_at": started, "ended_at": _when(r.get("end")),
                                 "exit_code": _int(r.get("rc")), "output": _b64(r.get("out"))})
        elif tag == "UIDS":
            for line in body:
                name, _, uid = line.partition(":")
                if name and (n := _int(uid, 0, 2**32)) is not None:
                    uids.setdefault(name, n)
        elif tag in ("PVE", "PBS", "J") and not host:
            continue
        elif tag == "PVE":
            section = pve
            pve["node"] = rest.strip()
        elif tag == "PBS":
            section = pbs
            pbs["node"] = rest.strip()
        elif tag == "J" and section is not None:
            section[rest.strip()] = _rows(body)

    for j in jobs:
        j["system"] = j["system"] or "run-parts" in j["command"]
        if "run-parts" in j["command"]:
            m = re.search(r"run-parts\s+(?:--\S+\s+)*(/\S+)", j["command"])
            if m:
                d = m.group(1).rstrip("/").rstrip(";")
                j["extra"]["scripts"] = periodic.get(d, [])
                j["name"] = d.split("/")[-1] + (f" ({len(periodic.get(d, []))} scripts)" if d in periodic else "")

    jobs += _each(timers.items(), "timer", lambda x: _timer_job(tkey, x[0], x[1], outs.get(x[1]["unit"])))

    if pve:
        jobs.extend(pve_jobs(pve))
    if pbs:
        jobs.extend(pbs_jobs(pbs))

    jobs = _each(jobs, "taak", _checked)

    # Een run telt alleen als de gebruiker van de job hem logde (of root): anders kan elke lokale gebruiker met
    # `logger -t hp-cron` een geslaagde run van een andere job melden (security review HP-01, E).
    owner = {j["wid"]: j["user"] for j in jobs if j.get("wid")}
    runs = [r for r in runs if r["wid"] in owner and r.pop("uid") in {0, uids.get(owner[r["wid"]], 0 if owner[r["wid"]] == "root" else -1)}]

    return _storable({"meta": meta, "jobs": jobs, "runs": runs, "cronlog": cronlog,
                      "log_ok": log_seen and bool(cronlog), "pve": pve, "pbs": pbs})


# Zo lang mogen de velden van een taak zijn (models.CronJob); PostgreSQL weigert anders de hele scan.
_MAX_LEN = {"source": 255, "schedule": 200, "name": 200}


def _checked(j: dict) -> dict:
    """Een taak die zeker te bewaren is, met zijn doelen."""
    if len(j["key"]) > 200:
        j["key"] = j["key"][:180] + ":" + h(j["key"])
    if len(j["user"]) > 64 or (j.get("wid") and len(j["wid"]) > 16):
        raise ValueError("gebruiker of id te lang")
    for k, n in _MAX_LEN.items():
        j[k] = str(j.get(k) or "")[:n]
    j.setdefault("targets", links.extract(j))
    return j


def _b64(s) -> str | None:
    if not s:
        return None
    try:
        return base64.b64decode(s).decode("utf-8", "replace")
    except (ValueError, TypeError):
        return None


def _cron_job(tkey: str, path: str, c: dict, system: bool) -> dict:
    command, wid = unwrap(c["command"])
    stype, sched = _sched_ok("cron", c["schedule"])
    key = f"{tkey}:{h('cron', path, c['user'], c['schedule'], command)}"
    return {"key": key, "kind": "cron", "source": path, "user": c["user"] or "root", "schedule": sched,
            "sched_type": stype, "command": command, "raw": c["command"], "name": _cron_name(command),
            "enabled": True, "system": system, "wid": wid, "monitored": bool(wid),
            "extra": {"line": c["line"], "rawline": c["raw"]}}


def _timer_job(tkey: str, unit_t: str, t: dict, out: str | None) -> dict:
    tv, uv = t["t"], t["u"]
    cal = _calendar(tv.get("TimersCalendar", ""))
    mono = _monotonic(tv.get("TimersMonotonic", ""))
    if cal:
        stype, sched = _sched_ok("calendar", cal[0])
    elif mono:
        stype, sched = "interval", str(int(mono))
    else:
        stype, sched = "none", ""
    status_code = uv.get("ExecMainStatus")
    result = uv.get("Result")
    last_run = _ts(tv.get("LastTriggerUSec"))
    status = None
    if last_run:
        status = "ok" if result == "success" and status_code in (None, "", "0") else "fout"
    started, ended = _ts(uv.get("ExecMainStartTimestamp")), _ts(uv.get("ExecMainExitTimestamp"))
    name = unit_t.removesuffix(".timer")
    return {"key": f"{tkey}:{h('timer', unit_t)}", "kind": "timer", "source": unit_t, "user": uv.get("User") or "root",
            "schedule": sched, "sched_type": stype, "command": _exec_cmd(uv.get("ExecStart", "")), "raw": "",
            "name": name, "enabled": tv.get("UnitFileState") not in ("disabled", "masked") and tv.get("ActiveState") == "active",
            "system": bool(SYSTEM_TIMER.match(name)), "wid": None, "monitored": False,
            "next_run_at": _ts(tv.get("NextElapseUSecRealtime")), "last_run_at": last_run, "last_status": status,
            "last_exit": _int(status_code),
            "last_duration": (ended - started).total_seconds() if started and ended and ended >= started else None,
            "extra": {"unit": t["unit"], "description": tv.get("Description", ""), "calendars": cal,
                      "fragment": uv.get("FragmentPath", ""), "output": out or None,
                      "started": started.isoformat() if started else None, "ended": ended.isoformat() if ended else None}}


# --- Proxmox VE --------------------------------------------------------------------------

def _cluster_id(pve: dict) -> str:
    for s in pve.get("status") or []:
        if s.get("type") == "cluster" and s.get("name"):
            return str(s["name"])[:100]
    return pve.get("node") or "pve"


def _said(s) -> str | None:
    return None if s is None else str(s)


def _task_status(s) -> str | None:
    s = str(s or "")
    if not s:
        return "bezig"
    return "ok" if s == "OK" or s.startswith("WARNINGS") else "fout"


def pve_jobs(pve: dict) -> list[dict]:
    cid = _cluster_id(pve)
    node = pve.get("node") or ""
    storages = {s.get("storage"): s for s in pve.get("storage") or [] if isinstance(s, dict)}
    guests = {n: r for r in pve.get("resources") or [] if isinstance(r, dict) and (n := _int(r.get("vmid"), 1))}
    tasks = [t for t in pve.get("tasks") or [] if isinstance(t, dict)]
    out = []

    def backup(b: dict) -> dict | None:
        if not b.get("id"):
            return None
        st = storages.get(b.get("storage"), {})
        vmids = [n for v in str(b.get("vmid") or "").split(",") if (n := _int(v, 1))]
        what = "alle VM's en CT's" if b.get("all") else ", ".join(
            f"{v} {guests.get(v, {}).get('name', '')}".strip() for v in vmids[:12]) or "selectie"
        stype, sched = _sched_ok("calendar", str(b.get("schedule") or "") or (f"{b.get('dow', '')} {b.get('starttime', '')}".strip()))
        return {
            "key": f"pve:{cid}:backup:{b['id']}", "kind": "pve-backup", "source": f"jobs.cfg {b['id']}", "user": "root",
            "schedule": sched, "sched_type": stype,
            "command": f"vzdump {('--all' if b.get('all') else ' '.join(map(str, vmids)))} --storage {b.get('storage', '?')}"
                       f" --mode {b.get('mode', 'snapshot')}",
            "raw": "", "name": str(b.get("comment") or "") or f"back-up naar {b.get('storage', '?')}",
            "enabled": str(b.get("enabled", 1)) not in ("0", "false"), "system": False, "wid": None, "monitored": False,
            "cluster": True,
            "extra": {"storage": b.get("storage"), "storage_type": st.get("type"), "server": st.get("server"),
                      "datastore": st.get("datastore") or st.get("export") or st.get("path"), "node": b.get("node"),
                      "vmids": vmids, "all": bool(b.get("all")), "what": what, "mode": b.get("mode"),
                      "nodes_seen": [node]},
            "targets": links.storage_target(b.get("storage"), st),
            "pve_tasks": [{"node": t.get("node") or node, "started_at": at,
                           "ended_at": _when(t.get("endtime")),
                           "status": _task_status(t.get("status")), "output": _said(t.get("status")), "vmid": t.get("id")}
                          for t in tasks if (at := _when(t.get("starttime")))],
        }
    rep = {str(r.get("id")): r for r in pve.get("repstatus") or [] if isinstance(r, dict)}

    def replication(r: dict) -> dict | None:
        if not r.get("id"):
            return None
        guest = _int(r.get("guest") or str(r["id"]).split("-")[0], 0) or 0
        s = rep.get(str(r["id"]), {})
        stype, sched = _sched_ok("calendar", str(r.get("schedule") or "*/15"))
        last = s.get("last_sync")
        job = {
            "key": f"pve:{cid}:repl:{r['id']}", "kind": "pve-repl", "source": f"replication.cfg {r['id']}", "user": "root",
            "schedule": sched, "sched_type": stype, "command": f"pvesr run --id {r['id']}", "raw": "",
            "name": f"replicatie {guest} {guests.get(guest, {}).get('name', '')} → {r.get('target')}".strip(),
            "enabled": not r.get("disable"), "system": False, "wid": None, "monitored": False, "cluster": True,
            "extra": {"guest": guest, "target": r.get("target"), "source_node": r.get("source") or guests.get(guest, {}).get("node"),
                      "rate": r.get("rate"), "fail_count": s.get("fail_count"), "error": s.get("error")},
            "targets": [{"type": "node", "ref": r.get("target"), "label": f"node {r.get('target')}", "via": "zfs-replicatie"}],
        }
        if s:
            job["last_run_at"] = _when(last)
            job["next_run_at"] = _when(s.get("next_sync"))
            job["last_status"] = "fout" if s.get("fail_count") or s.get("error") else ("ok" if last else None)
            d = s.get("duration")
            job["last_duration"] = d if isinstance(d, (int, float)) and 0 <= d < 1e9 else None
        return job

    out += _each(pve.get("backup") or [], "back-upjob", backup)
    out += _each(pve.get("replication") or [], "replicatie", replication)
    return out


# --- Proxmox Backup Server ------------------------------------------------------------------

def _pbs_task_match(tasks: list[dict], wtype: str, ident: str) -> list[dict]:
    hits = []
    for t in tasks:
        if t.get("worker_type") != wtype:
            continue
        wid = str(t.get("worker_id") or "")
        if wid == str(ident) or wid.endswith(f":{ident}"):
            hits.append(t)
    return hits


def pbs_jobs(pbs: dict) -> list[dict]:
    node = pbs.get("node") or "pbs"
    tasks = [t for t in pbs.get("pbs-tasks") or [] if isinstance(t, dict)]
    remotes = {r.get("name"): r for r in pbs.get("pbs-remote") or [] if isinstance(r, dict)}
    out = []

    def job(kind, ident, sched, name, command, targets, wtype, wident, extra):
        stype, sched = _sched_ok("calendar", str(sched)) if sched else ("none", "")
        tl = [{"started_at": at, "ended_at": _when(t.get("endtime")),
               "status": _task_status(t.get("status")), "output": _said(t.get("status"))}
              for t in _pbs_task_match(tasks, wtype, wident) if (at := _when(t.get("starttime")))]
        out.append({"key": f"pbs:{node}:{kind}:{ident}", "kind": kind, "source": f"{kind} {ident}", "user": "root",
                    "schedule": sched, "sched_type": stype, "command": command, "raw": "", "name": name,
                    "enabled": bool(sched), "system": False, "wid": None, "monitored": False, "extra": extra,
                    "targets": targets, "pbs_tasks": tl})

    def sync(s: dict) -> None:
        if not s.get("id"):
            return
        r = remotes.get(s.get("remote"), {})
        push = s.get("sync-direction") == "push"
        rlabel = f"{r.get('host') or s.get('remote')}/{s.get('remote-store')}"
        job("pbs-sync", s["id"], s.get("schedule"),
            f"sync {'naar' if push else 'van'} {s.get('remote') or 'lokaal'}:{s.get('remote-store')} {'←' if push else '→'} {s.get('store')}",
            f"proxmox-backup-manager pull {s.get('remote')} {s.get('remote-store')} {s.get('store')}",
            [{"type": "pbs", "ref": r.get("host") or s.get("remote") or "", "label": rlabel, "via": "pbs-sync",
              "dir": "out" if push else "in", "datastore": s.get("remote-store")}] if s.get("remote") else [],
            "syncjob", s["id"], {"store": s.get("store"), "remote": s.get("remote"), "remote_store": s.get("remote-store"),
                                 "remote_host": r.get("host"), "direction": "push" if push else "pull"})

    def verify(v: dict) -> None:
        if v.get("id"):
            job("pbs-verify", v["id"], v.get("schedule"), f"verify {v.get('store')}", f"verify {v.get('store')}",
                [{"type": "datastore", "ref": f"{node}/{v.get('store')}", "label": f"datastore {v.get('store')}", "via": "verify"}],
                "verificationjob", v["id"], {"store": v.get("store")})

    def prune(p: dict) -> None:
        if p.get("id"):
            job("pbs-prune", p["id"], p.get("schedule"), f"prune {p.get('store')}", f"prune {p.get('store')}",
                [{"type": "datastore", "ref": f"{node}/{p.get('store')}", "label": f"datastore {p.get('store')}", "via": "prune"}],
                "prunejob", p["id"], {"store": p.get("store")})

    def datastore(d: dict) -> None:
        if not d.get("name"):
            return
        if d.get("gc-schedule"):
            job("pbs-gc", d["name"], d.get("gc-schedule"), f"garbage collection {d['name']}", f"gc {d['name']}",
                [{"type": "datastore", "ref": f"{node}/{d['name']}", "label": f"datastore {d['name']}", "via": "gc"}],
                "garbage_collection", d["name"], {"store": d["name"], "path": d.get("path")})
        if d.get("prune-schedule"):
            job("pbs-prune", f"{d['name']}-oud", d.get("prune-schedule"), f"prune {d['name']}", f"prune {d['name']}",
                [{"type": "datastore", "ref": f"{node}/{d['name']}", "label": f"datastore {d['name']}", "via": "prune"}],
                "prune", d["name"], {"store": d["name"]})

    for key, fn in (("pbs-sync-job", sync), ("pbs-verify-job", verify), ("pbs-prune-job", prune),
                    ("pbs-datastore", datastore)):
        _each(pbs.get(key) or [], key, fn)
    return out


# --- Scripts die een job aanroept: tweede ronde, om ook daarin naar doelen te zoeken -------------

_SCRIPT = re.compile(r"(?<![\w/])(/(?:root|home|opt|srv|usr/local|etc/cron\.[a-z]+|etc/periodic/\w+|var/lib|scripts?)/[\w./@+-]+)")


USER_NAME = re.compile(r"[a-z_][a-z0-9_.-]{0,31}\$?")


def script_paths(jobs: list[dict]) -> list[tuple[str, str]]:
    """(pad, gebruiker van de job) voor de scripts die jobs aanroepen. Geen ".." (anders leest de scanner via
    /var/lib/../../etc/shadow wat hij wil), en alleen voor een gebruikersnaam die we veilig kunnen doorgeven."""
    seen: list[tuple[str, str]] = []

    def add(p: str, user: str) -> None:
        if ".." in p.split("/") or (p, user) in seen or p.startswith(WRAPPER) or not USER_NAME.fullmatch(user):
            return
        seen.append((p, user))

    for j in jobs:
        if j["kind"] not in ("cron", "timer"):
            continue
        user = j.get("user") or "root"
        for p in _SCRIPT.findall(j["command"]):
            add(p, user)
        for name in j.get("extra", {}).get("scripts", [])[:40]:
            m = re.search(r"run-parts\s+(?:--\S+\s+)*(/\S+)", j["command"])
            if m and not j["system"]:
                add(f"{m.group(1).rstrip('/')}/{name}", user)
    return seen[:80]


def read_scripts(items: list[tuple[str, str]]) -> str:
    """Elk script lezen met de rechten van de gebruiker van de job, niet met die van het dashboard (security review
    HP-01): wat die gebruiker zelf niet mag lezen, leest de scanner ook niet. De inhoud krijgt ":" ervoor (_blocks)."""
    out = []
    for path, user in items:
        f = shlex.quote(path)
        read = shlex.quote(f"[ -f {f} ] || exit 0; case \"$(head -c 4 -- {f} 2>/dev/null)\" in *ELF*) exit 0;; esac; "
                           f"head -c 40000 -- {f}")
        if user == "root":
            run = f"sh -c {read}"
        else:
            u = shlex.quote(user)
            run = (f"if command -v runuser >/dev/null 2>&1; then runuser -u {u} -- sh -c {read}; "
                   f"else su -s /bin/sh {u} -c {read}; fi")
        out.append(f"echo '@@SCRIPT '{f}; {{ {run}; }} 2>/dev/null </dev/null | sed 's/^/:/'")
    return "\n".join(out) + "\n"


def parse_scripts(text: str) -> dict[str, str]:
    return {rest.strip(): "\n".join(body) for tag, rest, body in _blocks(text) if tag == "SCRIPT" and any(body)}
