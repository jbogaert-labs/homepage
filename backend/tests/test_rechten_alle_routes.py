"""Security review 20/12: every route, called without login, by a read-only account (kijker) and by a read-only API
token. Deny by
default: whatever viewer.allowed() does not list must answer 401/403 (or 404/405/422 before it reaches any code
that changes something), and nothing outside that list may answer 2xx. A new route that forgets its check fails
here, instead of staying silently open."""

import re

import pytest
from fastapi.routing import APIRoute

from app import viewer
from app.main import app

from .test_alleen_lezen import _kijker
from .test_ronde27 import _bare

OPEN_PREFIXES = ("/api/auth/", "/api/openbaar/", "/api/push/", "/api/hooks/", "/.well-known/")
OPEN_PATHS = {"/api/healthz", "/api/ping", "/api/taal", "/api/security.txt", "/api/webpush/subscriptions/renew"}


def _routes():
    for r in app.router.routes:
        yield from getattr(getattr(r, "original_router", None), "routes", None) or [r]


def _calls() -> list[tuple[str, str]]:
    out = []
    for r in _routes():
        if not isinstance(r, APIRoute):
            continue
        path = re.sub(r"\{[^}]+:path\}", "a/b", r.path)
        path = re.sub(r"\{[^}]+\}", "1", path)
        if path.startswith(OPEN_PREFIXES) or path in OPEN_PATHS:
            continue
        for m in sorted(r.methods - {"HEAD", "OPTIONS"}):
            out.append((m, path))
    return sorted(set(out))


@pytest.mark.parametrize("who", ["kijker", "token", "anoniem"])
async def test_niets_buiten_de_lijst_lukt(authed, who):
    tok = (await authed.post("/api/tokens", json={"name": f"alle-routes-{who}"})).json()["token"]
    kijker = None
    if who == "kijker":
        kijker, _ = await _kijker(authed)
    wrong = []
    try:
        async with _bare() as bare:
            for method, path in _calls():
                # What a viewer may do (reading, and its own favourites) is checked in test_alleen_lezen. A token may
                # only read, so for a token every write must fail.
                if who != "anoniem" and viewer.allowed(method, path) and (method == "GET" or who == "kijker"):
                    continue
                if who == "anoniem":
                    r = await bare.request(method, path, json={}, headers={"X-Requested-With": "homepage"})
                elif who == "kijker":
                    r = await kijker.request(method, path, json={})
                else:
                    r = await bare.request(method, path, json={}, headers={"Authorization": f"Bearer {tok}"})
                if r.status_code < 300 or r.status_code >= 500:
                    wrong.append(f"{method} {path} -> {r.status_code}")
    finally:
        if kijker is not None:
            await kijker.aclose()
    assert not wrong, f"{who} kwam door (of liet de server falen): {wrong}"
