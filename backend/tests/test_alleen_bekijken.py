"""Zonder login en voor een kijker: elke route die open staat om te bekijken, geeft geen instellingen, foutdetails,
commandoregels of geheimen terug. Eén test per toegelaten route (zonderlogin_lezen.LEZEN)."""

from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app import zonderlogin_lezen
from app.masking import mask, mask_command, mask_view
from app.models import CheckResult, Event, Notification, ServiceState, UpdateRun

from .test_buitenaf import _db
from .test_zonder_login import LAN, _client, _mode

# Staat in elk veld waar een geheim of een detail kan zitten. Geen enkel antwoord mag dit bevatten.
MERK = "Zeer0Geheim"
NOW = datetime.now(timezone.utc)
CRON = f"0 3 * * *  curl -u beheer:{MERK} https://nas.voorbeeld.be/run --password {MERK}"


@pytest.fixture
async def gevuld(authed):
    page = (await authed.post("/api/pages", json={"name": "P"})).json()["id"]
    group = (await authed.post("/api/groups", json={"page_id": page, "name": "G"})).json()["id"]
    r = await authed.post("/api/services", json={
        "group_id": group, "name": "Tegel", "url": f"http://192.168.40.9/?token={MERK}", "notes": f"notitie {MERK}",
        "config": {"zabbix": MERK, "url": f"http://192.168.40.9/{MERK}"},
        "check": {"type": "http", "target": f"http://192.168.40.9/{MERK}", "body": MERK, "keyword": MERK,
                  "headers": {"X-Klant": MERK}, "webhook": f"https://hooks.voorbeeld.be/{MERK}"}})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    agen, db = await _db()
    db.add(ServiceState(service_id=sid, status="down", since=NOW, last_check=NOW, last_error=f"fout {MERK}",
                        note=f"kanttekening {MERK}", redirected_to=f"{MERK}.voorbeeld.be"))
    db.add(CheckResult(service_id=sid, ts=NOW, ok=False, error=f"fout {MERK}"))
    for kind in ("storing", "cron", "actie", "log", "melding", "toegang", "wijziging"):
        db.add(Event(kind=kind, level="err", title=f"{kind} gebeurd", body=f"{MERK} {CRON}", service_id=sid,
                     note=f"notitie {MERK}", data={"commando": CRON, "job_id": 7}))
    db.add(Event(kind="backup", level="err", title="Back-up mislukt", body=f"datastore vol, password={MERK}"))
    for source in ("monitor", "cron", "herstel", "log", "webhook", "auth"):
        db.add(Notification(level="err", title=f"{source} gemeld", body=f"{MERK} {CRON}", source=source, service_id=sid))
    db.add(UpdateRun(target="ssh:1", target_name="ct", status="fout", output=f"apt {MERK}", error=f"password={MERK}"))
    await db.commit()
    nid = (await db.execute(select(Notification.id).where(Notification.source == "cron"))).scalar_one()
    await agen.aclose()
    authed.sid, authed.nid = sid, nid
    return authed


def _pad(path: str, c) -> str:
    sid = c.sid
    path = path.replace("{service_id}", str(sid)).replace("{sid}", str(sid)).replace("{pid}", str(sid))
    path = path.replace("{notification_id}", str(c.nid)).replace("{run_id}", "1").replace("{sha}", "0" * 8)
    return path + {"/api/zoeken": "?q=a", "/api/ipreputatie": "?ip=x", "/api/klokweer/zoek": "?q=a"}.get(path, "")


@pytest.mark.parametrize("path", sorted(zonderlogin_lezen.LEZEN))
async def test_route_zonder_geheimen(gevuld, path):
    await _mode(gevuld, "thuis")
    async with _client(LAN) as c:
        r = await c.get(_pad(path, gevuld))
    assert r.status_code != 403, r.text
    assert MERK not in r.text, r.text[:2000]


async def test_beheerder_ziet_alles_nog(gevuld):
    """De tegenproef: met een echte login staat het er wel (anders bewijst de test hierboven niets)."""
    await _mode(gevuld, "thuis")
    for path in ("/api/layout", "/api/services/{service_id}", "/api/services/{service_id}/history", "/api/timeline",
                 "/api/services/{service_id}/history.csv", "/api/services/{sid}/incidents", "/api/notifications",
                 "/api/notifications/{notification_id}", "/api/netmap", "/api/status", "/api/overzicht",
                 "/api/updates/runs/{run_id}", "/api/attention", "/api/report"):
        r = await gevuld.get(_pad(path, gevuld))
        assert r.status_code == 200 and MERK in r.text, path


async def test_vorm_blijft_bruikbaar(gevuld):
    await _mode(gevuld, "thuis")
    async with _client(LAN) as c:
        s = (await c.get("/api/layout")).json()["pages"][0]["groups"][0]["services"][0]
        assert s["name"] == "Tegel" and s["beperkt"] is True and s["check"] == {"type": "http"} and s["config"] == {}
        assert s["url"] == "http://192.168.40.9/?token=***" and "notes" not in s
        assert (await c.get(f"/api/services/{gevuld.sid}")).json() == s
        items = (await c.get("/api/timeline")).json()["items"]
        cron = next(i for i in items if i["kind"] == "cron")
        assert cron["title"] == "cron gebeurd" and cron["body"] is None and cron["data"] == {"job_id": 7}
        assert next(i for i in items if i["kind"] == "backup")["body"] == "datastore vol, password=***"
        att = (await c.get("/api/attention")).json()["items"]
        assert next(i for i in att if i["key"] == f"down:{gevuld.sid}")["text"] == ""
    # Een echte login krijgt de tegel weer helemaal, en de volgende bezoeker zonder login niet.
    full = (await gevuld.get("/api/layout")).json()["pages"][0]["groups"][0]["services"][0]
    assert "beperkt" not in full and full["notes"] == f"notitie {MERK}"
    async with _client(LAN) as c:
        assert MERK not in (await c.get("/api/layout")).text


async def test_tijdlijn_maskeert_oude_commandoregels(gevuld):
    """Ook met login: een wachtwoord op de commandoregel van een cronjob hoort niet op de tijdlijn."""
    items = (await gevuld.get("/api/timeline?kind=cron")).json()["items"]
    assert "-u beheer:***" in items[0]["body"] and "--password ***" in items[0]["body"]


@pytest.mark.parametrize(("cmd", "want"), [
    ("mysqldump -uroot -pgeheim db", "mysqldump -uroot -p*** db"),
    ("mysqldump -p db", "mysqldump -p db"),
    ("curl -u jan:geheim https://x", "curl -u jan:*** https://x"),
    ("curl --user 'jan:ge heim' x", "curl --user 'jan:***' x"),
    ("restic --password-file /root/.pw backup", "restic --password-file *** backup"),
    ("tool --token abc --verbose", "tool --token *** --verbose"),
    ("sshpass -p 'a b' ssh x", "sshpass -p *** ssh x"),
    ("redis-cli -h x -a geheim ping", "redis-cli -h x -a *** ping"),
    ("mkdir -p /srv/a && tar -p x", "mkdir -p /srv/a && tar -p x"),
    ("PGPASSWORD=geheim pg_dump -U hp hp", "PGPASSWORD=*** pg_dump -U hp hp"),
])
def test_commandoregel(cmd, want):
    assert mask_command(cmd) == want


def test_mask_view_houdt_de_vorm():
    assert mask_view({"api_token": "abc", "tokens": [{"name": "x"}], "key": "token:12", "id": "token:1", "n": 3,
                      "token_ok": True, "t": "password=abc"}) == {
        "api_token": "***", "tokens": [{"name": "x"}], "key": "token:12", "id": "token:1", "n": 3,
        "token_ok": True, "t": "password=***"}
    assert mask("mkdir -p x") == "mkdir -p x"
