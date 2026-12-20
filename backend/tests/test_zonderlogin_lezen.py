"""Security review 20/12, HP-02: without login (mode "thuis"/"overal") a device at home may only VIEW the dashboard.
Everything else (secrets, export, audit log, SSH hosts, cron jobs, logs, scans, API test calls, settings and every
write) needs a real login. The list in app/zonderlogin_lezen.py is an allow-list: a new route stays closed until it is
added on purpose, and this test makes sure every GET route was classified."""

import re

import pytest
from fastapi.routing import APIRoute

from app import zonderlogin_lezen

from .test_rechten_alle_routes import _routes
from .test_ronde27 import _bare
from .test_zonder_login import LAN, _client, _mode

# GET routes that stay closed without login, with the reason. Everything not in LEZEN must be listed here.
DICHT = {
    # Secrets, credentials and who-did-what.
    "/api/webhooks", "/api/tokens", "/api/sleutels", "/api/export", "/api/revisions", "/api/revisions/{revision_id}/diff",
    "/api/auth/audit", "/api/auth/audit.csv", "/api/auth/audit/bewaren", "/api/auth/sessions", "/api/users",
    "/api/services/{service_id}/push", "/api/webpush/subscriptions", "/api/crashlog",
    # Settings (may hold API keys or decide who can log in).
    "/api/auth/forward/settings", "/api/auth/oidc/settings", "/api/auth/groep-logins", "/api/auth/groep-sessie",
    "/api/apis", "/api/apis/suggest", "/api/apis/herstel", "/api/zabbix", "/api/ntfy", "/api/statuspagina",
    "/api/widgetrij/settings", "/api/zoeken/settings", "/api/ipreputatie/settings", "/api/updates/settings",
    "/api/logs/setup", "/api/logs/rules", "/api/attention/setup", "/api/clusterforge/beheer", "/api/fabrieksreset",
    # SSH, cron, logs and configuration files: machine output that can contain credentials.
    "/api/ssh/keys", "/api/ssh/hosts", "/api/ssh/defaults", "/api/ssh/snippets", "/api/ssh/pin",
    "/api/cron", "/api/cron/summary", "/api/cron/agenda", "/api/cron/graph", "/api/cron/jobs/{job_id}",
    "/api/logs", "/api/logs/hosts", "/api/logs/histogram", "/api/configs", "/api/configs/versions",
    "/api/configs/versions/{vid}/diff", "/api/search", "/api/noodplan", "/api/actions", "/api/npm/routes",
    # Outbound calls with stored credentials, scans and dry runs.
    "/api/services/{service_id}/npm/hosts", "/api/services/{service_id}/clusterforge/clusters",
    "/api/security/check", "/api/exposure/proef", "/api/updates/auto/proef", "/api/updates/cleanup/proef",
    "/api/buitencheck/voorstel", "/api/buitencheck/script", "/api/nieuweservice/domein", "/api/nieuweservice/opties",
    "/api/nieuweservice/runs", "/api/nieuweservice/runs/{run_id}", "/api/nieuweservice/echt",
    "/api/nieuweservice/losse-dns", "/api/restoretest", "/api/restoretest/options", "/api/heal",
    "/api/runbooks", "/api/runbooks/{rid}/proef", "/api/runbooks/{rid}/runs", "/api/runbooks/runs/{run_id}",
    "/api/opruimen", "/api/opruimen/verborgen", "/api/opruimen/iconen", "/api/over/update",
    # Downloads and the terminal (these also need a fresh second factor).
    "/api/diagnose", "/api/crashlog/export", "/api/configs/versions/{vid}/download", "/api/noodplan/document",
    "/api/ssh/ready", "/api/fabrieksreset/backup",
}


def _needs_user(r) -> bool:
    def walk(d):
        for x in d.dependencies:
            if getattr(x.call, "__name__", "") == "current_user" or walk(x):
                return True
        return False
    return walk(r.dependant)


def _api_routes() -> list[APIRoute]:
    return [r for r in _routes() if isinstance(r, APIRoute) and _needs_user(r)]


def _fill(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "1", re.sub(r"\{[^}]+:path\}", "a/b", path))


def test_elke_get_route_kreeg_een_keuze():
    gets = {r.path for r in _api_routes() if "GET" in r.methods}
    assert not zonderlogin_lezen.LEZEN & DICHT
    assert gets >= zonderlogin_lezen.LEZEN, f"onbekend in LEZEN: {zonderlogin_lezen.LEZEN - gets}"
    missing = gets - zonderlogin_lezen.LEZEN - DICHT
    assert not missing, f"kies voor deze GET-routes: LEZEN (zonderlogin_lezen.py) of DICHT (deze test): {missing}"


async def test_zonder_login_alleen_bekijken(authed):
    await _mode(authed, "thuis")
    wrong = []
    async with _client(LAN) as c:
        for r in _api_routes():
            for method in sorted(r.methods - {"HEAD", "OPTIONS"}):
                resp = await c.request(method, _fill(r.path), json={})
                refused = resp.status_code == 403 and resp.json().get("detail") == "reauth_required"
                if zonderlogin_lezen.allowed(method, r.path):
                    if refused:
                        wrong.append(f"{method} {r.path} geweigerd")
                elif not refused:
                    wrong.append(f"{method} {r.path} -> {resp.status_code}")
    assert not wrong, wrong


async def test_geheimen_en_schrijven_vragen_een_echte_login(authed):
    """The concrete paths from the review: none of them works without login any more, all of them still work with a
    real login."""
    page = (await authed.post("/api/pages", json={"name": "P"})).json()["id"]
    group = (await authed.post("/api/groups", json={"page_id": page, "name": "G"})).json()["id"]
    sid = (await authed.post("/api/services", json={"group_id": group, "name": "Tegel", "url": "http://192.168.40.9"})).json()["id"]
    await _mode(authed, "thuis")
    calls = [("GET", "/api/webhooks", None), ("GET", "/api/export", None), ("GET", "/api/auth/audit", None),
             ("GET", "/api/ssh/hosts", None), ("GET", "/api/tokens?alle=1", None), ("POST", "/api/apis/1/try", {}),
             ("POST", "/api/cron/scan", {}), ("POST", "/api/ssh/pin/check", {}),
             ("PATCH", f"/api/services/{sid}", {"group_id": group, "name": "Tegel", "url": "http://192.168.40.66"}), ("DELETE", f"/api/services/{sid}", None),
             ("POST", "/api/services", {"group_id": group, "name": "nep", "url": "http://192.168.40.66"})]
    async with _client(LAN) as c:
        assert (await c.get("/api/layout")).status_code == 200
        assert (await c.get(f"/api/services/{sid}/history")).status_code == 200
        for method, url, body in calls:
            r = await c.request(method, url, json=body)
            assert r.status_code == 403 and r.json()["detail"] == "reauth_required", (method, url, r.text)
    # The local login keeps working, also in this mode.
    for url in ("/api/webhooks", "/api/export", "/api/auth/audit", "/api/ssh/hosts"):
        assert (await authed.get(url)).status_code == 200, url
    r = await authed.patch(f"/api/services/{sid}", json={"group_id": group, "name": "Tegel", "url": "http://192.168.40.10"})
    assert r.status_code == 200, r.text


@pytest.mark.parametrize("mode", ["thuis", "overal"])
async def test_api_token_valt_er_niet_onder(authed, mode):
    tok = (await authed.post("/api/tokens", json={"name": "wand"})).json()["token"]
    await _mode(authed, mode)
    async with _bare() as bare:
        r = await bare.get("/api/layout", headers={"Authorization": f"Bearer {tok}"})
        assert r.status_code == 200, r.text
