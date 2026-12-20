"""Security review 20/12 (ZAP active scan): an id larger than a 32-bit integer in the path made PostgreSQL fail
with a 500 ("value out of int32 range"), and above 2**63 SQLite too. Every int path parameter outside the range
now answers 404."""

import re

from fastapi.routing import APIRoute

from app.deps import ID_MAX, ID_MIN
from app.main import app


def _routes_with_int_ids():
    for r in app.router.routes:
        for sub in getattr(getattr(r, "original_router", None), "routes", None) or [r]:
            if isinstance(sub, APIRoute) and any(p.field_info.annotation is int for p in sub.dependant.path_params):
                yield sub


async def test_te_grote_ids_geven_404(authed):
    wrong = []
    routes = list(_routes_with_int_ids())
    assert len(routes) > 50
    for route in routes:
        ints = {p.name for p in route.dependant.path_params if p.field_info.annotation is int}
        for value in (ID_MAX + 1, ID_MIN - 1, 2**63 + 5):
            def fill(m, value=value, ints=ints):
                name = m.group(1).split(":")[0]
                return str(value) if name in ints else "x"
            path = re.sub(r"\{([^}]+)\}", fill, route.path)
            for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
                r = await authed.request(method, path, json={})
                if r.status_code != 404:
                    wrong.append(f"{method} {path} -> {r.status_code}")
    assert not wrong, wrong


async def test_gewone_ids_blijven_werken(authed):
    assert (await authed.get(f"/api/pages/{ID_MAX}")).status_code in (404, 405)
    r = await authed.get("/api/services/abc")
    assert r.status_code == 422  # geen getal: de gewone validatie
