"""Runbooks (verbeterplan ronde 3, stap 4): een opgeslagen reeks stappen over meerdere machines, met één knop en de
uitvoer per stap.

Een stap is een commando op een SSH-host uit de terminal (dezelfde login, dezelfde bevestigde hostsleutel). De stappen
lopen na elkaar, in de volgorde van de lijst: zo kan "alles netjes afsluiten" eerst de CT's en dan de nodes doen. Na
elke stap staat het resultaat in de database, zodat het venster meekijkt. Mislukt een stap (exitcode niet 0, time-out
of geen verbinding), dan stopt de run, tenzij de stap op "verder" staat.

De run loopt in de API (zoals Nieuwe service), niet in de worker: herstart de API halverwege, dan staat de run op
"onderbroken" en zie je welke stappen al gelopen zijn.

Op een cluster loopt een run op één node (RunbookRun.node). De andere nodes laten ze met rust tot ze veel langer loopt
dan haar stappen kunnen duren (die node is dan weg), en stoppen gebeurt via de database: de node die de run uitvoert,
ziet na elke stap dat ze op "gestopt" staat.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update

from .models import Runbook, RunbookRun, SshHost, this_node
from .ssh_exec import SshFail, connect, run as ssh_run
from .security import Unreadable
from .ssh_login import login_for

log = logging.getLogger("homepage.runbooks")

MAX_STEPS = 30
MAX_TIMEOUT = 1800
# Bovenop de time-out van elke stap: verbinden en het resultaat bewaren; en voor de hele run nog wat speling.
STEP_MARGIN, RUN_MARGIN = 60, 300
TAIL = 4000
# Runs die in dit proces lopen: run_id -> taak (voor stoppen, en om "onderbroken" te herkennen).
running: dict[int, asyncio.Task] = {}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def tail(s: str, n: int = TAIL) -> str:
    return s if len(s) <= n else "…" + s[-n:]


async def check_steps(db, steps: list[dict]) -> list[str]:
    """Wat ontbreekt om het runbook te kunnen draaien (leeg = in orde): onbekende hosts, hostsleutel nog niet bevestigd."""
    ids = {s["host_id"] for s in steps}
    hosts = {h.id: h for h in (await db.execute(select(SshHost).where(SshHost.id.in_(ids)))).scalars()} if ids else {}
    out = []
    for i, s in enumerate(steps, 1):
        h = hosts.get(s["host_id"])
        if h is None:
            out.append(f"Stap {i}: de SSH-host bestaat niet meer")
        elif not h.host_key:
            out.append(f"Stap {i}: open eerst één keer een terminal naar {h.name} (hostsleutel bevestigen)")
    return out


def max_duration(steps: list[dict]) -> timedelta:
    """Hoe lang een run met deze stappen hoogstens kan lopen."""
    return timedelta(seconds=sum(int(st.get("timeout") or 120) + STEP_MARGIN for st in steps) + RUN_MARGIN)


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=dt.tzinfo or timezone.utc)


def elsewhere(node: str | None, started_at: datetime, steps: list[dict], now: datetime | None = None) -> bool:
    """Loopt deze run (op "bezig") nog op een andere node? Een run zonder node is van voor migratie 0042: eigen."""
    if node is None or node == this_node():
        return False
    return _aware(started_at) + max_duration(steps) > (now or _now())


async def interrupted(db) -> int:
    """Runs die op "bezig" staan maar niet (meer) lopen: "onderbroken". Van deze node: wat niet in `running` staat;
    van een andere node: pas als ze langer loopt dan haar stappen kunnen duren (die node is weg)."""
    rows = (await db.execute(select(RunbookRun.id, RunbookRun.node, RunbookRun.started_at, Runbook.steps)
                             .join(Runbook, Runbook.id == RunbookRun.runbook_id)
                             .where(RunbookRun.status == "bezig"))).all()
    now = _now()
    ids = [i for i, node, started, steps in rows
           if i not in running and not elsewhere(node, started, steps or [], now)]
    if not ids:
        return 0
    # One UPDATE that still requires "bezig": a run that finished in the meantime (execute() writes its status and
    # only then leaves `running`) keeps its real status. Changing loaded objects instead could overwrite "fout" or
    # "klaar" with a stale "bezig" from this session.
    res = await db.execute(
        update(RunbookRun).where(RunbookRun.id.in_(ids), RunbookRun.status == "bezig")
        .values(status="onderbroken", finished_at=func.coalesce(RunbookRun.finished_at, now))
        .execution_options(synchronize_session=False))
    return res.rowcount or 0


async def _step(maker, step: dict) -> dict:
    """Eén stap: verbinden, uitvoeren, resultaat. Geen open transactie tijdens SSH."""
    t0 = time.monotonic()
    res = {"host_id": step["host_id"], "command": step["command"], "started": _now().isoformat()}
    async with maker() as db:
        h = await db.get(SshHost, step["host_id"])
        if h is None:
            return {**res, "status": "fout", "error": "SSH-host bestaat niet meer", "seconds": 0}
        res["host"] = h.name
        try:
            login = await login_for(db, h)
        except Unreadable as e:
            return {**res, "status": "fout", "error": str(e)[:300], "seconds": 0}
        await db.commit()
    try:
        async with connect(h, login) as conn:
            rc, out, err = await ssh_run(conn, step["command"], login, timeout=step.get("timeout") or 120)
        res.update(rc=rc, out=tail(out), err=tail(err), status="ok" if rc == 0 else "fout")
    except SshFail as e:
        res.update(status="fout", error=str(e)[:300])
    res["seconds"] = round(time.monotonic() - t0, 1)
    return res


async def execute(maker, run_id: int, steps: list[dict]) -> None:
    status = "klaar"
    # De resultaten houdt de run zelf bij en schrijft ze telkens volledig weg: niet lezen, aanvullen en terugschrijven,
    # want een lezing die net een stap te vroeg kwam, gooide dan de laatste stap weg.
    results: list[dict] = []
    try:
        for i, step in enumerate(steps):
            res = await _step(maker, step)
            results.append({"step": i + 1, **res})
            async with maker() as db:
                r = await db.get(RunbookRun, run_id)
                r.results = list(results)
                stop = r.status == "gestopt"  # gestopt vanaf een andere node (routers/runbooks.stop_run)
                await db.commit()
            if stop:
                status = "gestopt"
                break
            if res["status"] != "ok":
                status = "fout"
                if step.get("on_error", "stop") == "stop":
                    break
    except asyncio.CancelledError:
        status = "gestopt"
    except Exception:  # de run nooit op "bezig" laten staan
        log.exception("runbook %s mislukt", run_id)
        status = "fout"
    finally:
        try:
            async with maker() as db:
                r = await db.get(RunbookRun, run_id)
                if r is not None:
                    r.status, r.finished_at, r.results = status, _now(), list(results)
                    await db.commit()
        finally:
            running.pop(run_id, None)


def run_out(r: RunbookRun) -> dict:
    return {"id": r.id, "runbook_id": r.runbook_id, "status": r.status, "started_at": r.started_at,
            "finished_at": r.finished_at, "results": r.results or []}


def runbook_out(b: Runbook, last: RunbookRun | None = None) -> dict:
    return {"id": b.id, "name": b.name, "description": b.description, "steps": b.steps or [],
            "updated_at": b.updated_at, "last_run": run_out(last) if last else None}
