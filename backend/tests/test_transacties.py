"""Databaseonderzoek DB-14: de periodieke taken van de worker houden geen transactie open terwijl een externe API
antwoordt. Elke taak draait hier echt; elk verzoek naar buiten kijkt of er een sessie een transactie met verbinding heeft."""
from contextlib import asynccontextmanager

import httpx
import pytest

from app import clusterforge_sync, secapi
from app.config import get_settings
from app.db import get_db
from app.main import app
from app.models import ApiConnection, AppState
from app.monitoring import autotegels, cluster, clusterforge, network, routes, worker as worker_mod
from app.monitoring.checks import HttpClients
from app.security import encrypt_json

from .test_integrations import _group, _svc

TILES = {
    "npm": {"username": "a@example.com", "password": "x"}, "portainer": {"key": "x"},
    "proxmoxbackupserver": {"username": "a@pbs!b", "password": "x"}, "proxmox": {"username": "a@pve!b", "password": "x"},
    "opnsense": {"key": "x", "secret": "x"}, "cloudflared": {"token": "x"}, "homeassistant": {"token": "x"},
    "clusterforge": {"token": "x"},
}


@pytest.fixture
async def world(authed, monkeypatch):
    sessions, bad, asked = [], [], []

    @asynccontextmanager
    async def maker():
        agen = app.dependency_overrides[get_db]()
        db = await agen.__anext__()
        sessions.append(db)
        try:
            yield db
        finally:
            sessions.remove(db)
            await agen.aclose()

    def handler(req: httpx.Request) -> httpx.Response:
        asked.append(req.url.host)
        for db in sessions:
            tx = db.sync_session.get_transaction()
            if tx is not None and tx._connections:
                bad.append(str(req.url))
        return httpx.Response(500)
    http = HttpClients(httpx.MockTransport(handler))
    monkeypatch.setattr(secapi, "make_client", lambda *a, **kw: httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(get_settings(), "experimental_plugins", True)
    g = await _group(authed)
    ids = {}
    for t, secrets in TILES.items():
        for i in (1, 2):  # de tweede: ook na wat de eerste schreef geen transactie open
            config = {"nodes": {"node": {"power": "sensor.x"}}, "account": "a" * 32} if t in ("homeassistant", "cloudflared") else None
            ids[t] = await _svc(authed, g, t, f"https://{t}{i}.example.com", config=config, secrets=secrets, name=f"{t}{i}")
    async with maker() as db:
        db.add(ApiConnection(name="CF", kind="clusterforge", category="overig", url="https://cfapi.example.com",
                             config={}, secrets=encrypt_json({"token": "x"})))
        for key, value in ((autotegels.KEY, {"docker": True, "npm": True}),
                           (clusterforge_sync.STATE_KEY, {"service_id": ids["clusterforge"]}),
                           ("ssh_defaults", {"auto_sync": True})):
            st = await db.get(AppState, key)
            if st:
                st.value = value
            else:
                db.add(AppState(key=key, value=value))
        await db.commit()
    w = worker_mod.Worker(maker)
    w.http = http
    return w, asked, bad


async def test_periodieke_taken_zonder_open_transactie(world):
    w, asked, bad = world
    await w.periodic()
    await w.capacity()
    await w.network(True)
    await w.ssh_sync()
    await w.health("snapshots")
    for fn in (cluster.run_cluster, routes.refresh, clusterforge.run_sync, clusterforge_sync.run):
        await w.step(fn.__name__, lambda db, fn=fn: fn(db, w.http))
    assert bad == []
    # De taken vroegen echt iets, ook aan de tweede tegel van elke soort.
    missing = [f"{t}{i}.example.com" for t in ("npm", "portainer", "proxmoxbackupserver", "proxmox", "opnsense", "homeassistant")
               for i in (1, 2) if f"{t}{i}.example.com" not in asked]
    assert missing == [], (missing, sorted(set(asked)))
    assert "cfapi.example.com" in asked and "clusterforge2.example.com" in asked and "api.cloudflare.com" in asked
    assert "www.cisa.gov" in asked and httpx.URL(network.IP_SOURCES[0]).host in asked
