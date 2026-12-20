"""Verbeterplan ronde 3, stap 4: runbooks (een reeks stappen over meerdere machines)."""

import asyncio
from contextlib import asynccontextmanager

from app import runbooks as rb
from app.models import SshHost
from app.ssh_exec import SshFail
from app.ssh_login import Login

from .test_capacity import _db


async def _hosts():
    agen, db = await _db()
    a = SshHost(name="plex", host="192.168.40.60", host_key="ssh-ed25519 AAAA")
    b = SshHost(name="pve50", host="192.168.40.50", host_key="ssh-ed25519 BBBB")
    c = SshHost(name="nieuw", host="192.168.40.70")
    db.add_all([a, b, c])
    await db.commit()
    ids = a.id, b.id, c.id
    await agen.aclose()
    return ids


def _fake_ssh(monkeypatch, answers: dict, calls: list):
    """answers: host -> (rc, out) of een SshFail; calls krijgt (host, commando) per stap."""
    @asynccontextmanager
    async def connect(h, login):
        a = answers.get(h.host)
        if isinstance(a, SshFail):
            raise a
        yield h.host

    async def run(conn, script, login, timeout=120):
        calls.append((conn, script))
        a = answers[conn]
        if a == "traag":
            await asyncio.sleep(30)
        return a[0], a[1], ""

    async def login_for(db, h):
        return Login(username="root", key=None, password=None)

    monkeypatch.setattr(rb, "connect", connect)
    monkeypatch.setattr(rb, "ssh_run", run)
    monkeypatch.setattr(rb, "login_for", login_for)


async def _wait(authed, run_id):
    # In-memory SQLite in the tests shares ONE connection between all sessions: a GET that runs between the run's
    # write and its commit can commit or roll back the run's work on that connection (on PostgreSQL every session has
    # its own connection). So first let the run task finish, then read it like the app does.
    if (task := rb.running.get(run_id)) is not None:
        await asyncio.wait({task}, timeout=5)
    for _ in range(100):
        r = (await authed.get(f"/api/runbooks/runs/{run_id}")).json()
        if r["status"] != "bezig":
            return r
        await asyncio.sleep(0.02)
    raise AssertionError("run blijft bezig")


async def test_maken_proef_en_uitvoeren(authed, monkeypatch):
    plex, pve, nieuw = await _hosts()
    calls = []
    _fake_ssh(monkeypatch, {"192.168.40.60": (0, "gestopt\n"), "192.168.40.50": (1, "nee")}, calls)
    body = {"name": "Alles afsluiten", "steps": [
        {"host_id": plex, "command": "systemctl stop plexmediaserver"},
        {"host_id": pve, "command": "shutdown -h now", "timeout": 60},
        {"host_id": plex, "command": "echo nooit"}]}
    r = await authed.post("/api/runbooks", json=body)
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    p = (await authed.get(f"/api/runbooks/{rid}/proef")).json()
    assert [s["host"] for s in p["steps"]] == ["plex", "pve50", "plex"] and p["problems"] == []
    assert calls == []  # de proef voert niets uit

    r = await authed.post(f"/api/runbooks/{rid}/run")
    assert r.status_code == 202, r.text
    done = await _wait(authed, r.json()["id"])
    # Stap 2 mislukt (exit 1) en staat op stop: stap 3 loopt niet.
    assert done["status"] == "fout"
    assert [(x["host"], x["status"], x.get("rc")) for x in done["results"]] == [("plex", "ok", 0), ("pve50", "fout", 1)]
    assert done["results"][0]["out"] == "gestopt\n"
    assert calls == [("192.168.40.60", "systemctl stop plexmediaserver"), ("192.168.40.50", "shutdown -h now")]
    lst = (await authed.get("/api/runbooks")).json()["runbooks"]
    assert lst[0]["last_run"]["status"] == "fout"
    runs = (await authed.get(f"/api/runbooks/{rid}/runs")).json()["runs"]
    assert [(x["status"], x["steps"], x["failed"]) for x in runs] == [("fout", 2, 1)] and "results" not in runs[0]
    assert (await authed.get("/api/runbooks/9999/runs")).status_code == 404


async def test_verder_na_fout_en_geen_verbinding(authed, monkeypatch):
    plex, pve, _ = await _hosts()
    calls = []
    _fake_ssh(monkeypatch, {"192.168.40.60": SshFail("SSH naar 192.168.40.60 mislukt: time-out"),
                            "192.168.40.50": (0, "ok")}, calls)
    rid = (await authed.post("/api/runbooks", json={"name": "Twee", "steps": [
        {"host_id": plex, "command": "uptime", "on_error": "verder"},
        {"host_id": pve, "command": "uptime"}]})).json()["id"]
    run_id = (await authed.post(f"/api/runbooks/{rid}/run")).json()["id"]
    done = await _wait(authed, run_id)
    assert done["status"] == "fout"
    assert [x["status"] for x in done["results"]] == ["fout", "ok"]
    assert "time-out" in done["results"][0]["error"]


async def test_hostsleutel_nodig_en_stoppen(authed, monkeypatch):
    plex, _, nieuw = await _hosts()
    calls = []
    _fake_ssh(monkeypatch, {"192.168.40.60": "traag"}, calls)
    rid = (await authed.post("/api/runbooks", json={"name": "Nieuw", "steps": [
        {"host_id": nieuw, "command": "uptime"}]})).json()["id"]
    r = await authed.post(f"/api/runbooks/{rid}/run")
    assert r.status_code == 409 and "hostsleutel" in r.json()["detail"]
    # Een lange stap stoppen: de run staat op gestopt.
    rid = (await authed.post("/api/runbooks", json={"name": "Lang", "steps": [
        {"host_id": plex, "command": "sleep 600"}]})).json()["id"]
    run_id = (await authed.post(f"/api/runbooks/{rid}/run")).json()["id"]
    await asyncio.sleep(0.05)
    assert (await authed.post(f"/api/runbooks/{rid}/run")).status_code == 409  # loopt al
    assert (await authed.post(f"/api/runbooks/runs/{run_id}/stop")).status_code == 200
    assert (await _wait(authed, run_id))["status"] == "gestopt"
    assert (await authed.delete(f"/api/runbooks/{rid}")).status_code == 200


async def test_onderbroken_na_herstart(authed):
    plex, _, _ = await _hosts()
    rid = (await authed.post("/api/runbooks", json={"name": "X", "steps": [
        {"host_id": plex, "command": "true"}]})).json()["id"]
    from app.models import RunbookRun
    agen, db = await _db()
    db.add(RunbookRun(runbook_id=rid, status="bezig", results=[]))
    await db.commit()
    await agen.aclose()
    lst = (await authed.get("/api/runbooks")).json()["runbooks"]
    assert lst[0]["last_run"]["status"] == "onderbroken"


async def test_afgelopen_run_wordt_niet_onderbroken(authed):
    """Security review 20/12 (flaky in CI): interrupted() read the "bezig" runs, the run then finished (status
    written, then removed from `running`) before the loop checked `running`, and the stale object overwrote "fout"
    with "onderbroken". Now one UPDATE that still requires "bezig" in the database."""
    plex, _, _ = await _hosts()
    rid = (await authed.post("/api/runbooks", json={"name": "Y", "steps": [
        {"host_id": plex, "command": "true"}]})).json()["id"]
    from sqlalchemy import update

    from app.models import RunbookRun
    agen, db = await _db()
    run = RunbookRun(runbook_id=rid, status="bezig", results=[])
    db.add(run)
    await db.commit()
    run_id = run.id
    db.expunge_all()

    class FinishesDuringRead:
        """The session of interrupted(): right after its first query the run finishes, as execute() would."""
        def __init__(self, real):
            self.real, self.first = real, True

        async def execute(self, *a, **kw):
            res = await self.real.execute(*a, **kw)
            if self.first:
                self.first = False
                res = res.freeze()  # the rows as read, before the run finished
                agen2, other = await _db()
                await other.execute(update(RunbookRun).where(RunbookRun.id == run_id).values(status="fout"))
                await other.commit()
                await agen2.aclose()
                return res()
            return res

        def __getattr__(self, name):
            return getattr(self.real, name)

    assert await rb.interrupted(FinishesDuringRead(db)) == 0
    await db.commit()
    await agen.aclose()
    assert (await authed.get(f"/api/runbooks/runs/{run_id}")).json()["status"] == "fout"


async def test_run_op_een_andere_node(authed, monkeypatch):
    """Cluster: een run die op een andere node loopt, zet deze node niet op "onderbroken" (dat deed hij elke keer dat
    je de lijst opende via een andere node), telt mee als "loopt al", en stoppen gaat via de database: die node stopt
    na de stap die loopt. Pas als ze langer loopt dan haar stappen kunnen duren, is die node weg: onderbroken."""
    from datetime import datetime, timedelta, timezone

    from app.models import RunbookRun

    plex, _, _ = await _hosts()
    rid = (await authed.post("/api/runbooks", json={"name": "Elders", "steps": [
        {"host_id": plex, "command": "apt-get -y upgrade", "timeout": 600}]})).json()["id"]
    agen, db = await _db()
    run = RunbookRun(runbook_id=rid, status="bezig", results=[], node="andere-node")
    old = RunbookRun(runbook_id=rid, status="bezig", results=[], node="weg-node",
                     started_at=datetime.now(timezone.utc) - timedelta(hours=2))
    db.add_all([run, old])
    await db.commit()
    run_id, old_id = run.id, old.id
    await agen.aclose()
    await authed.get("/api/runbooks")
    assert (await authed.get(f"/api/runbooks/runs/{run_id}")).json()["status"] == "bezig"
    assert (await authed.get(f"/api/runbooks/runs/{old_id}")).json()["status"] == "onderbroken"
    r = await authed.post(f"/api/runbooks/{rid}/run")
    assert r.status_code == 409 and "loopt al" in r.json()["detail"]
    assert (await authed.delete(f"/api/runbooks/{rid}")).status_code == 409
    assert (await authed.post(f"/api/runbooks/runs/{run_id}/stop")).status_code == 200
    assert (await authed.get(f"/api/runbooks/runs/{run_id}")).json()["status"] == "gestopt"
    assert (await authed.post(f"/api/runbooks/runs/{old_id}/stop")).status_code == 409


async def test_gestopt_vanaf_een_andere_node(authed, monkeypatch):
    """De node die de run uitvoert, ziet na een stap dat een andere node ze op "gestopt" zette, en stopt."""
    from sqlalchemy import update

    from app.models import RunbookRun

    plex, pve, _ = await _hosts()
    calls = []
    _fake_ssh(monkeypatch, {"192.168.40.60": (0, "ok"), "192.168.40.50": (0, "ok")}, calls)
    orig = rb._step

    async def step_then_stop(maker, step):
        res = await orig(maker, step)
        async with maker() as db:
            await db.execute(update(RunbookRun).values(status="gestopt"))
            await db.commit()
        return res
    monkeypatch.setattr(rb, "_step", step_then_stop)
    rid = (await authed.post("/api/runbooks", json={"name": "Twee", "steps": [
        {"host_id": plex, "command": "echo 1"}, {"host_id": pve, "command": "echo 2"}]})).json()["id"]
    run_id = (await authed.post(f"/api/runbooks/{rid}/run")).json()["id"]
    done = await _wait(authed, run_id)
    assert done["status"] == "gestopt" and len(done["results"]) == 1 and len(calls) == 1


def test_max_duur():
    assert rb.max_duration([{"timeout": 600}, {}]).total_seconds() == 600 + 120 + 2 * rb.STEP_MARGIN + rb.RUN_MARGIN


async def test_invoer(authed):
    plex, _, _ = await _hosts()
    assert (await authed.post("/api/runbooks", json={"name": "Leeg", "steps": []})).status_code == 422
    assert (await authed.post("/api/runbooks", json={"name": "Spatie", "steps": [
        {"host_id": plex, "command": "   "}]})).status_code == 422
    assert (await authed.post("/api/runbooks", json={"name": "Te lang", "steps": [
        {"host_id": plex, "command": "x", "timeout": 99999}]})).status_code == 422
