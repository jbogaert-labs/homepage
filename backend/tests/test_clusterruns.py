"""Bug audit (H2): an API that starts only marks its own manual update runs and new-service runs as interrupted. A run
of another node keeps running there; it only counts as interrupted once that node is gone (no report for over two
hours, or its API restarted after the run began)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app import clusterruns, nieuweservice
from app.models import AppState, UpdateRun, this_node
from app.monitoring import upgrade

from .test_beveiliging import _db

NOW = datetime.now(timezone.utc)
OTHER = "andere-node"


def _iso(d: datetime) -> str:
    return d.replace(microsecond=0).isoformat()


async def _nodes(db, at: datetime, started: datetime) -> None:
    db.add(AppState(key="nodes", value={OTHER: {"at": _iso(at), "started": _iso(started)}}))
    await db.flush()


def test_gone():
    nodes = {OTHER: {"at": _iso(NOW - timedelta(minutes=30)), "started": _iso(NOW - timedelta(days=1))}}
    assert not clusterruns.gone(OTHER, NOW - timedelta(minutes=5), nodes, NOW)
    assert clusterruns.gone("onbekend", NOW, nodes, NOW)
    # Silent for too long.
    assert clusterruns.gone(OTHER, NOW - timedelta(minutes=5), nodes, NOW + timedelta(hours=3))
    # Restarted after the run began.
    assert clusterruns.gone(OTHER, NOW - timedelta(days=2), nodes, NOW)
    assert clusterruns.mine(None) and clusterruns.mine(this_node()) and not clusterruns.mine(OTHER)


async def test_updates_van_een_andere_node_blijven_lopen(client):
    agen, db = await _db()
    try:
        await _nodes(db, NOW - timedelta(minutes=10), NOW - timedelta(days=1))
        runs = {
            "eigen": UpdateRun(target="ssh:1", target_name="a", trigger="manueel", status="installeren",
                               node=this_node()),
            "oud": UpdateRun(target="ssh:2", target_name="b", trigger="manueel", status="wacht", node=None),
            "elders": UpdateRun(target="ssh:3", target_name="c", trigger="manueel", status="installeren", node=OTHER),
            "elders_wacht": UpdateRun(target="ssh:4", target_name="d", trigger="manueel", status="wacht", node=OTHER),
        }
        db.add_all(runs.values())
        await db.flush()
        assert await upgrade.mark_interrupted(db, ("manueel",)) == 2
        await db.flush()
        status = {k: r.status for k, r in runs.items()}
        assert status == {"eigen": "fout", "oud": "fout", "elders": "installeren", "elders_wacht": "wacht"}
        # The other node still counts as busy for that machine.
        busy = (await db.execute(select(UpdateRun.id).where(UpdateRun.target == "ssh:3",
                                                            UpdateRun.status.not_in(upgrade.DONE)))).first()
        assert busy is not None
        # The hourly check leaves them while the node reports, and marks them once it is gone.
        assert await upgrade.mark_interrupted(db, ("manueel",), own=False) == 0
        st = await db.get(AppState, "nodes")
        st.value = {OTHER: {"at": _iso(NOW - timedelta(hours=3)), "started": _iso(NOW - timedelta(days=1))}}
        await db.flush()
        assert await upgrade.mark_interrupted(db, ("manueel",), own=False) == 2
        assert runs["elders"].status == "fout" and runs["elders"].error == "onderbroken door herstart"
    finally:
        await agen.aclose()


async def test_nachtelijke_runs_zijn_van_de_enige_worker(client):
    agen, db = await _db()
    try:
        await _nodes(db, NOW, NOW - timedelta(days=1))
        r = UpdateRun(target="ssh:5", target_name="e", trigger="auto", status="installeren", node=OTHER)
        db.add(r)
        await db.flush()
        assert await upgrade.mark_interrupted(db, ("auto",)) == 1
    finally:
        await agen.aclose()


async def test_nieuwe_service_van_een_andere_node(client):
    agen, db = await _db()
    try:
        await _nodes(db, NOW - timedelta(minutes=10), NOW - timedelta(days=1))
        mine = {"id": "ns-1", "kind": "maken", "status": "bezig", "at": _iso(NOW), "node": this_node(), "steps": []}
        other = {"id": "ns-2", "kind": "maken", "status": "bezig", "at": _iso(NOW), "node": OTHER,
                 "steps": [{"status": "bezig"}]}
        db.add(AppState(key=nieuweservice.STATE_KEY, value={"runs": [mine, other]}))
        await db.flush()
        assert nieuweservice.effective(other)["status"] == "bezig" and not nieuweservice.effective(other)["can_undo"]
        assert nieuweservice.effective(mine)["status"] == "onderbroken"
        assert nieuweservice.busy({"runs": [other]})["id"] == "ns-2"
        assert await nieuweservice.mark_interrupted(db) == 1
        assert await nieuweservice.mark_interrupted(db, own=False) == 0
        st = await db.get(AppState, "nodes")
        st.value = {OTHER: {"at": _iso(NOW), "started": _iso(NOW + timedelta(minutes=1))}}  # restarted since
        await db.flush()
        assert await nieuweservice.mark_interrupted(db, own=False) == 1
        runs = (await db.get(AppState, nieuweservice.STATE_KEY)).value["runs"]
        assert [r["status"] for r in runs] == ["onderbroken", "onderbroken"]
    finally:
        await agen.aclose()


def test_vaste_nodenaam_in_docker(monkeypatch):
    """Bug audit (M5): in Docker the hostname is the container id; compose.yaml sets one fixed name."""
    monkeypatch.setenv("HOMEPAGE_NODE_NAME", "Docker")
    assert this_node() == "docker"
    monkeypatch.setenv("HOMEPAGE_NODE_NAME", " ")
    assert this_node() != ""
