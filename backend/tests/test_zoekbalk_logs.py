"""Nakijkronde 22/12 (S4): de zoekbalk vraagt de logregels apart, zodat tegels niet op een dag aan logs wachten."""
from datetime import datetime, timedelta, timezone

from app.db import get_db
from app.main import app
from app.models import LogEntry


async def test_logregels_apart(authed):
    page = (await authed.post("/api/pages", json={"name": "P"})).json()["id"]
    group = (await authed.post("/api/groups", json={"page_id": page, "name": "G"})).json()["id"]
    await authed.post("/api/services", json={"group_id": group, "name": "Zoekdienst", "notes": "zoekdienst notitie"})
    agen = app.dependency_overrides[get_db]()
    db = await agen.__anext__()
    db.add(LogEntry(ts=datetime.now(timezone.utc) - timedelta(minutes=1), host="pve50", severity=6,
                    msg="zoekdienst herstart"))
    await db.commit()
    kinds = lambda r: {g["kind"] for g in r.json()["groups"]}
    alles = await authed.get("/api/search?q=zoekdienst")
    assert "log" in kinds(alles)
    zonder = await authed.get("/api/search?q=zoekdienst&logs=nee")
    assert "log" not in kinds(zonder)
    alleen = await authed.get("/api/search?q=zoekdienst&logs=alleen")
    assert kinds(alleen) == {"log"}
    assert (await authed.get("/api/search?q=zoekdienst&logs=x")).status_code == 422
