"""Nakijkronde 22/12 (G1): Nederlandse resten in de Engelse versie, met de demodata."""
from contextlib import asynccontextmanager

from app import demo, i18n
from app.db import get_db
from app.main import app

EN = {"X-Taal": "en"}


@asynccontextmanager
async def _maker():
    gen = app.dependency_overrides[get_db]()
    db = await gen.__anext__()
    try:
        yield db
    finally:
        await gen.aclose()


def test_korte_sjablonen_alleen_met_getallen():
    assert i18n.tr("3 uur", "en") == "3 h"
    assert i18n.tr("Plex uur", "en") == "Plex uur"
    assert i18n.tr("HTTP 502 · sinds 2 dagen", "en") == "HTTP 502 · for 2 days"
    assert i18n.tr("reageert niet · sinds 3 uur", "en") == "not responding · for 3 h"


async def test_aandacht_widgets_en_checklist_in_het_engels(authed):
    await demo.seed(days=1, step_min=60, maker=_maker)
    att = (await authed.get("/api/attention", headers=EN)).json()
    down = [i for i in att["items"] if i["key"].startswith("down:")]
    assert down and " · for " in down[0]["text"] and " · sinds " not in down[0]["text"]
    w = (await authed.get("/api/widgetrij/settings", headers=EN)).json()
    titels = {k["key"]: k["title"] for k in w["kinds"]}
    assert titels["beveiliging"] == "Security" and titels["weer"] == "Weather" and titels["agenda"] == "Calendar"
    setup = (await authed.get("/api/attention/setup", headers=EN)).json()
    groepen = {g["key"]: g["title"] for g in setup["groups"]}
    assert groepen["netwerk"] == "Network" and groepen["beveiliging"] == "Security"
    titels = {r["title"] for g in setup["groups"] for r in g["rows"]}
    assert "Netwerk" not in titels and "Domeinen" not in titels and "SSH-standaardlogin" not in titels


async def test_fabrieksreset_zin_in_het_engels(authed):
    p = (await authed.get("/api/fabrieksreset", headers=EN)).json()
    assert p["zin"] == "ERASE EVERYTHING"
    r = await authed.post("/api/fabrieksreset", headers=EN, json={"zin": "nee"})
    assert r.status_code == 400 and r.json()["detail"] == "Type ERASE EVERYTHING to confirm"


async def test_testronde_resten_in_het_engels(authed):
    """Testronde 22/12: plugin-uitleg (Branding), dreigingsfeeds, API-sleutels en het noodplan."""
    from datetime import datetime, timedelta, timezone

    from app.monitoring import noodplan

    plugins = (await authed.get("/api/plugins", headers=EN)).json()
    huisstijl = next(p for p in plugins if p["key"] == "huisstijl")
    assert huisstijl["naam"] == "Branding" and "logo" in huisstijl["uitleg"] and "eigen" not in huisstijl["uitleg"]
    assert next(p for p in plugins if p["key"] == "ipreputatie")["naam"] == "IP reputation"
    feeds = (await authed.get("/api/dreiging", headers=EN)).json()["feeds"]
    assert next(f for f in feeds if f["feed"] == "spamhaus")["uitleg"] == "networks on the DROP list"
    d = (await authed.get("/api/sleutels", headers=EN)).json()
    teksten = [x.get("tekst") or "" for a in d["per_app"] for x in a["diensten"]]
    assert not any("vandaag" in t or "gedeeld met" in t or "nog niet" in t for t in teksten)
    token = i18n.taal_var.set("en")
    now = datetime.now(timezone.utc)
    try:
        probs = noodplan.problems({"at": (now - timedelta(days=40)).isoformat(), "masked": 1,
                                   "masked_kinds": ["token"]}, now)
    finally:
        i18n.taal_var.reset(token)
    assert all("geleden" not in t and "geheim" not in t for _, t in probs), probs
