"""Ronde 16 nr. 4: exporteren als services.yaml van homepage.dev, en weer importeren."""
import yaml

from app.routers.importexport import homepage_dev


class _S:
    def __init__(self, name, url=None, icon=None, description=None, check=None):
        self.name, self.url, self.icon, self.description, self.check = name, url, icon, description, check


class _G:
    def __init__(self, name, services):
        self.name, self.services = name, services


class _P:
    def __init__(self, name, groups):
        self.name, self.groups = name, groups


def test_omzetten():
    media = _P("Media", [_G("Films", [
        _S("Plex", "https://plex.example", "plex.svg", "films", {"type": "http"}),
        _S("NAS", "https://nas.example:5001", "mdi-nas", check={"type": "ping"}),
        _S("Router", None, check={"type": "ping", "target": "192.168.40.1"}),
        _S("API", "https://api.example", check={"type": "http", "target": "https://api.example/health"}),
        _S("Kaal")])])
    [g] = homepage_dev([media])
    assert g == {"Films": [
        {"Plex": {"href": "https://plex.example", "description": "films", "icon": "plex.svg",
                  "siteMonitor": "https://plex.example"}},
        {"NAS": {"href": "https://nas.example:5001", "icon": "mdi-nas", "ping": "nas.example"}},
        {"Router": {"ping": "192.168.40.1"}},
        {"API": {"href": "https://api.example", "siteMonitor": "https://api.example/health"}},
        {"Kaal": {}}]}
    two = homepage_dev([media, _P("Net", [_G("Routers", [])])])
    assert [next(iter(x)) for x in two] == ["Media / Films", "Net / Routers"]


async def test_export_en_terug(authed):
    pid = (await authed.post("/api/pages", json={"name": "Media"})).json()["id"]
    gid = (await authed.post("/api/groups", json={"page_id": pid, "name": "Films"})).json()["id"]
    r = await authed.post("/api/services", json={"group_id": gid, "name": "Plex", "url": "https://plex.example",
                                                 "check": {"type": "http", "interval": 60}})
    assert r.status_code in (200, 201), r.text
    r = await authed.get(f"/api/export?page_id={pid}&format=homepage")
    assert r.status_code == 200 and 'filename="services-media.yaml"' in r.headers["content-disposition"]
    assert yaml.safe_load(r.text) == [{"Films": [{"Plex": {"href": "https://plex.example",
                                                          "siteMonitor": "https://plex.example"}}]}]
    assert 'filename="services.yaml"' in (await authed.get("/api/export?format=homepage")).headers["content-disposition"]
    assert (await authed.get("/api/export?format=xml")).status_code == 422
    # Terug importeren als homepage.dev: dezelfde tegel met een HTTP-check.
    r = await authed.post("/api/import", json={"yaml": (await authed.get(f"/api/export?page_id={pid}&format=homepage")).text,
                                               "page_name": "Terug"})
    assert r.status_code == 200, r.text
    assert r.json()["services"] == 1


async def test_export_in_de_auditlog(authed):
    """Ronde 16 nr. 6: elke export (alles, een pagina, homepage.dev) staat in de auditlog."""
    pid = (await authed.post("/api/pages", json={"name": "Media"})).json()["id"]
    await authed.get("/api/export")
    await authed.get(f"/api/export?page_id={pid}&format=homepage")
    rows = (await authed.get("/api/auth/audit?action=export")).json()
    rows = rows.get("items", rows) if isinstance(rows, dict) else rows
    details = [r["detail"] for r in rows]
    assert {"format": "homepage", "page": "Media"}.items() <= details[0].items()
    assert details[1]["format"] == "eigen" and "page" not in details[1]


async def test_export_en_versies_zonder_sleutels_in_adressen(authed):
    """Security review 20/12 (HP-08): a key in a tile address, a check target or the config (an ICS feed with
    ?apikey=) is masked in every export format and in the revision diff; the stored tile keeps it."""
    from .test_integrations import _group

    g = await _group(authed)
    r = await authed.post("/api/services", json={
        "group_id": g, "name": "Agenda", "url": "https://cal.example/feed.ics?apikey=GEHEIM1234",
        "check": {"type": "http", "target": "https://cal.example/health?token=GEHEIM5678",
                  "webhook": "https://chat.example/hooks/GEHEIM9999"},
        "config": {"feeds": ["https://cal.example/a.ics?apikey=GEHEIMabcd"], "password": "GEHEIMefgh"}})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    for fmt in ("eigen", "homepage", "dashy"):
        text = (await authed.get(f"/api/export?format={fmt}")).text
        assert "GEHEIM" not in text, (fmt, text)
    eigen = yaml.safe_load((await authed.get("/api/export")).text)
    tile = eigen["pages"][-1]["groups"][-1]["services"][-1]
    assert tile["url"] == "https://cal.example/feed.ics?apikey=***" and tile["config"]["password"] == "***"
    revs = (await authed.get("/api/revisions")).json()
    diff = (await authed.get(f"/api/revisions/{revs[0]['id']}/diff")).json()
    assert diff["changes"] and "GEHEIM" not in str(diff)
    assert (await authed.get(f"/api/services/{sid}")).json()["url"].endswith("apikey=GEHEIM1234")
