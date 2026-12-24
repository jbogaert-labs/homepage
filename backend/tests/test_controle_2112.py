"""Security review 20/12: HP-13 (token rule with a meaningless cookie), HP-16 (/api/healthz tells nothing and changes
nothing) and HP-17d (checks cannot send proxy headers)."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import update

from app import werkerslot
from app.models import Session
from app.schemas import CheckIn, without_frontend_headers

from .test_buitenaf import _db
from .test_ronde27 import _bare


async def test_token_met_een_nepcookie_blijft_alleen_lezen(authed):
    tok = (await authed.post("/api/tokens", json={"name": "wand"})).json()["token"]
    async with _bare() as bare:
        h = {"Authorization": f"Bearer {tok}", "X-Requested-With": "homepage", "Cookie": "hp_session=x"}
        for method, path in (("POST", "/api/auth/logout"), ("GET", "/api/auth/totp/enroll"),
                             ("POST", "/api/auth/password/nieuw"), ("GET", "/api/webhooks")):
            r = await bare.request(method, path, headers=h, json={})
            assert r.status_code == 403 and "API-token" in r.json()["detail"], (method, path, r.text)
        assert (await bare.get("/api/layout", headers=h)).status_code == 200


async def test_token_met_een_verlopen_sessiecookie_blijft_alleen_lezen(authed):
    """A session that has expired but is still in the table (housekeeping removes it later) is no session either: the
    token rule applies, on every request."""
    tok = (await authed.post("/api/tokens", json={"name": "wand"})).json()["token"]
    cookie = authed.cookies.get("hp_session")
    agen, db = await _db()
    await db.execute(update(Session).values(expires_at=datetime.now(timezone.utc) - timedelta(minutes=5)))
    await db.commit()
    await agen.aclose()
    async with _bare() as bare:
        h = {"Authorization": f"Bearer {tok}", "X-Requested-With": "homepage", "Cookie": f"hp_session={cookie}"}
        for method, path in (("GET", "/api/auth/sessions"), ("GET", "/api/auth/state"), ("POST", "/api/auth/logout"),
                             ("GET", "/api/auth/totp/enroll"), ("GET", "/api/webhooks")):
            r = await bare.request(method, path, headers=h, json={})
            assert r.status_code == 403 and "API-token" in r.json()["detail"], (method, path, r.text)
        assert (await bare.get("/api/layout", headers=h)).status_code == 200
        # Without a token the expired cookie is simply not signed in.
        assert (await bare.get("/api/auth/sessions", headers={"Cookie": f"hp_session={cookie}"})).status_code == 401


async def test_healthz_zonder_namen_en_zonder_vrijgeven(authed, monkeypatch):
    from app.monitoring import watchdog

    async def ziek(db):
        return False

    async def slot(db, now=None):
        return {"houder": "node-twee", "houder_pid": 4242, "houder_idle_s": 900, "wachtend": ["node-een"],
                "wacht_s": 900, "verweesd": True}
    released = []

    async def release(db, s):
        released.append(s["houder_pid"])
        return True
    monkeypatch.setattr(watchdog, "healthy", ziek)
    monkeypatch.setattr(watchdog, "_healthz", None)
    monkeypatch.setattr(werkerslot, "status", slot)
    monkeypatch.setattr(werkerslot, "release_if_orphaned", release)
    async with _bare() as bare:
        r = await bare.get("/api/healthz")
    assert r.status_code == 503 and r.json()["worker"] == "wacht op slot"
    assert "node-" not in r.text and "slot" not in r.json() and released == []
    # The API's own watchdog releases it instead.
    await watchdog._release_orphaned_slot(None)
    assert released == [4242]


@pytest.mark.parametrize("name", ["X-Forwarded-For", "x-forwarded-proto", "Forwarded", "X-Real-IP", "CF-Connecting-IP",
                                  "X-Homepage-Via-CF", "True-Client-IP"])
def test_check_mag_geen_proxyheaders_sturen(name):
    with pytest.raises(ValueError, match="proxy"):
        CheckIn.model_validate({"type": "http", "target": "http://192.168.40.9/", "headers": {name: "192.168.40.1"}})
    # A check stored before this change does not send it either.
    assert without_frontend_headers({name: "x", "Accept": "y"}) == {"Accept": "y"}


@pytest.mark.parametrize(("pattern", "bad"), [("(a+)+", True), (r"(\w*\s?)*$", True), ("(?:x+y?)*z", True),
                                              (r"(\d+\.){3}\d+", False), ("error|fail", False),
                                              ("sshd.*Failed password", False), ("^.*timeout.*$", False),
                                              # A repeated choice whose parts can match the same text.
                                              ("(a|aa)+$", True), ("(a|a)*$", True), (r"(\w|.)*x", True),
                                              ("(aa?)*$", True), ("(a?){30}a{30}", True), ("(A|aa)*$", True),
                                              (r"(?:(a|aa){5}){6}$", True), (r"(\w+\s?){9}$", True),
                                              (r"(?:error|\w)+$", True), ("((?:a|aa)|x)*$", True),
                                              (r"(?=(a|aa)+$)a", True),
                                              # The next character decides: one way to read the line.
                                              ("(foo|far)+", False), (r'"(?:[^"\\]|\\.)*"', False),
                                              (r"(\S+ ){12}x", False), (r"(?:, \d|; \w)*", False),
                                              (r"(?:\d{1,3}\.){3}\d{1,3}", False), ("(warn|warning)s?", False),
                                              (r"(?:Failed|Invalid) (?:password|user) for \S+", False)])
def test_regex_met_geneste_herhaling(pattern, bad):
    from app.regexveilig import risky
    assert risky(pattern) is bad


async def test_logregel_met_geneste_herhaling_geweigerd_en_overgeslagen(authed):
    from app.models import LogRule
    from app.syslog.server import Rules

    r = await authed.post("/api/logs/rules", json={"name": "traag", "pattern": "(a+)+$"})
    assert r.status_code == 422 and "herhaling" in r.text, r.text
    assert (await authed.post("/api/logs/rules", json={"name": "ok", "pattern": "Failed password"})).status_code in (200, 201)
    r = await authed.post("/api/logs/rules", json={"name": "traag", "pattern": "(a|aa)+$"})
    assert r.status_code == 422 and "overlap" in r.text, r.text
    rules = Rules()
    rules.set([LogRule(name="oud", pattern="(a+)+$", max_severity=7, level="warn", cooldown_minutes=0, enabled=True),
               LogRule(name="keuze", pattern="(a|aa)+$", max_severity=7, level="warn", cooldown_minutes=0, enabled=True),
               LogRule(name="goed", pattern="fail", max_severity=7, level="warn", cooldown_minutes=0, enabled=True)])
    assert [r.name for r, _ in rules.rules] == ["goed"]


async def test_import_eigen_formaat_met_de_grenzen_van_een_tegel(authed):
    """HP-12: a description of 150,000 characters is cut like the other formats; an invalid type or a mapping as name
    skips that tile and says so, instead of a 500 on PostgreSQL."""
    import yaml as _yaml

    doc = {"version": 1, "pages": [{"name": "Import", "groups": [{"name": "G", "services": [
        {"name": "Lang", "description": "x" * 150_000, "url": "https://lang.example"},
        {"name": "Type", "type": "t" * 300},
        {"name": "Mapping", "type": {"a": 1}},
        {"name": {"geen": "tekst"}},
        {"name": "Geheim", "secrets": {"key": "waarde", "fout": {"x": 1}}},
        {"name": "Gewoon", "url": "https://gewoon.example"}]}]}]}
    r = await authed.post("/api/import", json={"yaml": _yaml.safe_dump(doc)})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["services"] == 3 and len(out["tiles_skipped"]) == 3, out
    layout = (await authed.get("/api/layout")).json()
    tiles = {s["name"]: s for p in layout["pages"] for g in p["groups"] for s in g["services"]}
    assert len(tiles["Lang"]["description"]) == 255 and "Gewoon" in tiles and "Type" not in tiles


def test_links_van_een_api_alleen_http():
    from app.routers.integrations import safe_links

    data = {"sections": [{"href": "javascript:alert(1)", "rows": [[{"v": "a", "href": "https://ci.example/run/1"},
                                                                    {"v": "b", "href": "data:text/html,x"},
                                                                    {"v": "c", "href": " JavaScript:alert(1)"}]]}],
            "href": "http://192.168.40.9/"}
    out = safe_links(data)
    assert out["href"] == "http://192.168.40.9/" and out["sections"][0]["href"] is None
    assert [c.get("href") for c in out["sections"][0]["rows"][0]] == ["https://ci.example/run/1", None, None]
