"""Plugin Widgets (Jonas, 2026-12-07)."""
from datetime import datetime, timezone

import httpx
import pytest

from app.models import AppState
from app.routers import widgets

from .test_buitenaf import _db

ICS = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:a@x
DTSTART:{start}
DTEND:{end}
SUMMARY:Tandarts
END:VEVENT
END:VCALENDAR
"""


async def _set(key, value):
    agen, db = await _db()
    try:
        st = await db.get(AppState, key)
        if st:
            st.value = value
        else:
            db.add(AppState(key=key, value=value))
        await db.commit()
    finally:
        await agen.aclose()


async def test_standaard_en_leeg(authed, monkeypatch):
    async def geen(url):
        raise widgets.IntegrationError("Agenda niet bereikbaar (ConnectError)")
    monkeypatch.setattr(widgets, "_ics_text", geen)
    widgets._cache.clear()
    r = await authed.get("/api/widgetrij")
    assert r.status_code == 200, r.text
    items = {i["key"]: i for i in r.json()["items"]}
    assert list(items) == list(widgets.KINDS)
    assert items["zabbix"]["text"] == "Geen Zabbix-tegel ingesteld" and items["zabbix"]["leeg"] is True
    # Geen agenda vast in de code: zonder ICS-adres is het kaartje leeg.
    assert items["agenda"]["leeg"] is True
    s = (await authed.get("/api/widgetrij/settings")).json()
    assert s["ics"] == "" and s["nas"] == "nas"
    await authed.put("/api/widgetrij/settings", json={**s, "ics": "http://192.168.1.20:5269/ics"})
    widgets._cache.clear()
    items = {i["key"]: i for i in (await authed.get("/api/widgetrij")).json()["items"]}
    assert "leeg" not in items["agenda"]
    assert items["agenda"]["level"] == "warn" and "niet bereikbaar" in items["agenda"]["text"]


async def test_zabbix_en_agenda(authed, monkeypatch):
    await _set("zabbix", {"service_id": 1, "hosts": [{"id": "10", "name": "nas01"}],
                          "problems": [{"host_id": "10", "name": "Schijf bijna vol", "severity": 4},
                                       {"host_id": "10", "name": "Trage ping", "severity": 2}]})
    now = datetime.now(timezone.utc)
    stamp = lambda h: (now.replace(minute=0, second=0, microsecond=0) + __import__("datetime").timedelta(hours=h)) \
        .strftime("%Y%m%dT%H%M%SZ")

    async def fake(url):
        return ICS.format(start=stamp(26), end=stamp(27))
    monkeypatch.setattr(widgets, "_ics_text", fake)
    s = (await authed.get("/api/widgetrij/settings")).json()
    await authed.put("/api/widgetrij/settings", json={**s, "ics": "http://192.168.1.20:5269/ics"})
    widgets._cache.clear()
    items = {i["key"]: i for i in (await authed.get("/api/widgetrij")).json()["items"]}
    z = items["zabbix"]
    assert z["level"] == "err" and z["text"] == "2 open alarm(en)"
    assert z["rows"][0] == {"t": "Schijf bijna vol", "s": "nas01", "level": "err"}
    a = items["agenda"]
    assert a["rows"] and a["rows"][0]["t"] == "Tandarts"


async def test_instellingen(authed):
    r = await authed.put("/api/widgetrij/settings", json={"aan": ["weer", "nas"], "ics": "", "nas": "synology", "dagen": 3})
    assert r.status_code == 200, r.text
    assert r.json()["aan"] == ["weer", "nas"] and r.json()["ics"] == ""
    assert [i["key"] for i in (await authed.get("/api/widgetrij")).json()["items"]] == ["weer", "nas"]
    assert (await authed.put("/api/widgetrij/settings", json={"aan": ["onzin"]})).status_code == 422
    assert (await authed.put("/api/widgetrij/settings", json={"aan": [], "ics": "file:///etc/passwd"})).status_code == 400
    assert (await authed.put("/api/widgetrij/settings", json={"aan": [], "ics": "http://127.0.0.1/x"})).status_code == 400


async def test_kapotte_widget(authed, monkeypatch):
    async def kapot(db, cfg):
        raise KeyError("geheim")
    monkeypatch.setitem(widgets.WIDGETS, "nas", ("NAS", kapot))
    await authed.put("/api/widgetrij/settings", json={"aan": ["nas", "backups"]})
    items = (await authed.get("/api/widgetrij")).json()["items"]
    assert items[0]["text"] == "Mislukt (KeyError)" and items[1]["key"] == "backups"


async def test_plugin_uit_en_kijker(authed):
    from .test_alleen_lezen import _kijker
    c, _ = await _kijker(authed)
    try:
        assert (await c.get("/api/widgetrij")).status_code == 403
    finally:
        await c.aclose()
    assert (await authed.put("/api/plugins/widgets", json={"aan": False})).status_code == 200
    assert (await authed.get("/api/widgetrij")).status_code == 404


async def test_agenda_fout_wordt_even_onthouden(monkeypatch):
    calls = []

    async def get(self, url, **kw):
        calls.append(url)
        raise httpx.ConnectError("weg")
    monkeypatch.setattr(httpx.AsyncClient, "get", get)
    widgets._cache.clear()
    for _ in range(2):
        with pytest.raises(widgets.IntegrationError, match="niet bereikbaar"):
            await widgets._ics_text("http://192.0.2.1/ics")
    assert len(calls) == 1
    widgets._cache.clear()


async def test_trage_agenda_houdt_de_rij_niet_op(authed, monkeypatch):
    """Een agenda die niet antwoordt: de rij komt na WACHT terug met "Bezig met ophalen…", het ophalen loopt door en
    de volgende keer staat het resultaat er. Een tweede verzoek start geen tweede download."""
    import asyncio
    import time

    now = datetime.now(timezone.utc)
    stamp = lambda h: (now.replace(minute=0, second=0, microsecond=0) + __import__("datetime").timedelta(hours=h)) \
        .strftime("%Y%m%dT%H%M%SZ")
    calls, release = [], asyncio.Event()

    async def traag(url):
        calls.append(url)
        await release.wait()
        return widgets._store("ics:" + url, widgets.ICS_TTL, ICS.format(start=stamp(26), end=stamp(27)))
    monkeypatch.setattr(widgets, "_ics_text", traag)
    monkeypatch.setattr(widgets, "WACHT", 0.2)
    await authed.put("/api/widgetrij/settings", json={"aan": ["agenda", "zabbix"], "ics": "http://192.168.1.20:5269/ics"})
    widgets._cache.clear()
    t0 = time.monotonic()
    r1, r2 = await asyncio.gather(authed.get("/api/widgetrij"), authed.get("/api/widgetrij"))
    assert time.monotonic() - t0 < 2
    for r in (r1, r2):
        a = {i["key"]: i for i in r.json()["items"]}["agenda"]
        assert a["bezig"] is True and a["level"] is None
    assert len(calls) == 1
    release.set()
    for _ in range(50):
        if not widgets._bezig:
            break
        await asyncio.sleep(0.01)
    a = {i["key"]: i for i in (await authed.get("/api/widgetrij")).json()["items"]}["agenda"]
    assert "bezig" not in a and a["rows"][0]["t"] == "Tandarts"


async def test_trage_clusterforge_wacht_niet(authed, monkeypatch):
    import asyncio

    from .test_integrations import _group, _svc

    sid = await _svc(authed, await _group(authed), "clusterforge", "http://192.168.1.30:8080", name="cf")
    await _set("clusterforge_beheer", {"service_id": sid})
    release = asyncio.Event()

    class Traag:
        async def get(self, path):
            await release.wait()
            return {"items": [{"title": "Upgrade", "status": "running"}]}
    monkeypatch.setattr(widgets, "build", lambda svc, clients: Traag())
    monkeypatch.setattr(widgets, "WACHT", 0.2)
    await authed.put("/api/widgetrij/settings", json={"aan": ["clusterforge"]})
    widgets._cache.clear()
    cf = (await authed.get("/api/widgetrij")).json()["items"][0]
    assert cf["bezig"] is True
    release.set()
    for _ in range(50):
        if not widgets._bezig:
            break
        await asyncio.sleep(0.01)
    cf = (await authed.get("/api/widgetrij")).json()["items"][0]
    assert cf["text"] == "1 taak/taken bezig" and cf["rows"][0]["t"] == "Upgrade"
