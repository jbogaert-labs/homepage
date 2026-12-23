"""Verbeterplan ronde 3, stap 2: achtergrondtaken (cronwrapper, tijdzone, toestand van verwijderde tegels)."""

import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app import tilestate
from app.config import apply_timezone, get_settings, tzinfo
from app.cron import probe, wrap
from app.models import AppState, Notification

from .test_capacity import _db
from .test_integrations import _group, _svc


def test_wrapper_v2_klein_resultaat_en_eigen_map():
    s = wrap.HP_CRON
    assert wrap.VERSION_MARK in s
    # Het resultaat past op één syslogregel: alleen de laatste 400 bytes (base64 ≈ 540 tekens).
    assert "tail -c 400" in s and "tail -c 3000" not in s
    # Geen vaste map onder /var/lib (een cronjob die niet als root draait, kan daar niet schrijven).
    assert "/var/lib/hp-cron" not in s and "mktemp -d" in s and 'rm -rf "$DIR"' in s


def test_scan_werkt_een_oude_wrapper_bij():
    sc = probe.script(set())
    assert wrap.VERSION_MARK in sc and "/usr/local/bin/hp-cron.new" in sc
    # Alleen als hij er al staat: de scan zet nergens een wrapper die er niet was.
    assert wrap.upgrade_script().startswith("if [ -f /usr/local/bin/hp-cron ]")


def test_tijdzone_uit_de_instelling(monkeypatch):
    old_tz = time.tzname
    import os
    before = os.environ.get("TZ")
    try:
        monkeypatch.setattr(get_settings(), "timezone", "Europe/Brussels")
        assert apply_timezone() == "Europe/Brussels"
        winter = datetime(2026, 1, 4, 2, 0, tzinfo=timezone.utc)
        assert winter.astimezone().strftime("%H:%M") == "03:00"
        assert str(tzinfo()) == "Europe/Brussels"
        monkeypatch.setattr(get_settings(), "timezone", "Mars/Olympus")
        assert apply_timezone() is None and str(tzinfo()) == "Europe/Brussels"
        # Bug audit (L9): the process uses the same fallback as tzinfo().
        assert winter.astimezone().strftime("%H:%M") == "03:00" and os.environ["TZ"] == "Europe/Brussels"
    finally:
        if before is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = before
        time.tzset()
    assert time.tzname == old_tz


async def test_toestand_van_een_verwijderde_tegel_gaat_mee(authed):
    g = await _group(authed)
    sid = await _svc(authed, g, "", "https://tunnel.example.com", name="Tunnel")
    other = await _svc(authed, g, "", "https://gw.example.com", name="GW")
    agen, db = await _db()
    db.add(AppState(key=f"net_tunnel:{sid}", value={"items": [{"name": "thuis", "status": "down"}],
                                                    "reported": ["thuis"]}))
    db.add(AppState(key=f"net_gw:{other}", value={}))
    db.add(AppState(key="net_tunnel:99999", value={}))
    # Databaseonderzoek DB-19: deze drie bleven staan.
    for k in ("npm_seen", "docker_seen", "pbs_last"):
        db.add(AppState(key=f"{k}:{sid}", value={}))
        db.add(AppState(key=f"{k}:{other}", value={}))
    await db.commit()
    await agen.aclose()
    assert (await authed.delete(f"/api/services/{sid}")).status_code == 200
    agen, db = await _db()
    keys = set((await db.execute(select(AppState.key).where(AppState.key.like("net_%")))).scalars())
    assert keys == {f"net_gw:{other}", "net_tunnel:99999"}
    assert await db.get(AppState, f"npm_seen:{sid}") is None and await db.get(AppState, f"pbs_last:{sid}") is None
    assert await db.get(AppState, f"docker_seen:{other}") is not None
    assert await tilestate.purge(db) == 1
    await db.commit()
    keys = set((await db.execute(select(AppState.key).where(AppState.key.like("net_%")))).scalars())
    assert keys == {f"net_gw:{other}"}
    await agen.aclose()


class _Res:
    def __init__(self, v):
        self.v = v

    def scalar(self):
        return self.v


class _PgDb:
    """Net genoeg van een AsyncSession op PostgreSQL voor db_connections."""

    def __init__(self, mx, reserved, used, nodes=None):
        self.nodes = AppState(key="nodes", value=nodes) if nodes else None
        self.vals = {"max_connections": mx, "superuser_reserved_connections": reserved}
        self.used = used

        class _B:
            class dialect:
                name = "postgresql"
        self.bind = _B

    async def get(self, model, key):
        return self.nodes

    async def execute(self, stmt):
        sql = str(stmt)
        for k, v in self.vals.items():
            if k in sql:
                return _Res(str(v))
        return _Res(self.used)


async def test_genoeg_databaseverbindingen():
    from app.health import selfcheck

    ok = await selfcheck.db_connections(_PgDb(200, 3, 12))
    assert ok["level"] is None and ok["need"] == 75
    krap = await selfcheck.db_connections(_PgDb(60, 3, 12))
    assert krap["level"] == "warn" and "max_connections op minstens 78" in krap["why"]
    druk = await selfcheck.db_connections(_PgDb(200, 3, 170))
    assert druk["level"] == "warn" and "170 van de 197" in druk["why"]

    # Databaseonderzoek DB-13: op een cluster een API en syslog per node; een node die weg is, telt niet mee.
    now = datetime.now(timezone.utc)
    nodes = {n: {"at": now.isoformat()} for n in ("a", "b", "c")} | {"weg": {"at": (now - timedelta(days=2)).isoformat()}}
    c = await selfcheck.db_connections(_PgDb(100, 3, 12, nodes))
    assert c["nodes"] == 3 and c["need"] == 3 * 25 + 40 + 10 and c["level"] == "warn"
    assert "minstens 128" in c["why"] and "3 nodes" in c["why"]
    assert (await selfcheck.db_connections(_PgDb(200, 3, 12, nodes)))["level"] is None


async def test_back_up_op_een_andere_node_telt(authed, tmp_path, monkeypatch):
    """Databaseonderzoek DB-09: de zelfcontrole loopt op één node, de dump kan op een andere staan."""
    from app import nodesleutel
    from app.health import selfcheck as sc

    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    monkeypatch.setattr(sc, "disk", lambda p: None)
    agen, db = await _db()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    fresh = {"name": "homepage-2026-12-23.dump", "size": 5, "at": (now - timedelta(hours=3)).isoformat()}

    async def run(nodes, prev=None):
        for k, v in (("nodes", nodes), (sc.STATE_KEY, prev or {"first_seen": (now - timedelta(days=9)).isoformat()})):
            st = await db.get(AppState, k)
            if st:
                st.value = v
            else:
                db.add(AppState(key=k, value=v))
        await db.commit()
        v = await sc.run_selfcheck(db, offsite_on=False)
        await db.commit()
        return v
    a, b = {"at": now.isoformat(), "backup": None}, {"at": now.isoformat(), "backup": fresh}
    v = await run({"node1": a, "node2": b})
    assert not v["stale"] and v["last_backup"]["node"] == "node2"
    assert v["cluster_backups"] == [{"node": "node2", "name": fresh["name"], "at": fresh["at"]}]
    # node2 is weg: wanneer en waar de laatste lukte, blijft bekend.
    v = await run({"node1": a, "node3": a}, v)
    assert not v["stale"] and v["last_backup"]["node"] == "node2" and v["cluster_backups"] == []
    v = await run({"node1": a, "node3": a}, {**v, "last_backup": {**v["last_backup"], "at": (now - timedelta(days=2)).isoformat()}})
    assert v["stale"]
    note = (await db.execute(select(Notification).where(Notification.title.startswith("Geen recente")))).scalar_one()
    assert "op node2" in note.body and "clusterforge.md" in note.body
    # Eén node: alleen de eigen map telt.
    assert (await run({"node1": a}, {**v, "last_backup": {"node": "node1", **fresh}}))["stale"]
    # Elke node meldt zijn eigen nieuwste dump.
    (tmp_path / "homepage-2026-12-22.dump").write_bytes(b"x")
    nodes = await nodesleutel.report(db)
    assert nodes[nodesleutel.node_name()]["backup"]["name"] == "homepage-2026-12-22.dump"
    await agen.aclose()
