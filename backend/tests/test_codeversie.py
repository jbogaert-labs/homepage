"""Gebouwd zonder herstart: API en worker zien dat ze oudere code draaien dan er op schijf staat."""

from app import codeversie as cv


async def test_herstart_nodig(authed, monkeypatch):
    r = (await authed.get("/api/version")).json()
    assert r["herstart_api"] is False and r["herstart_worker"] is False and r["api_gestart"]
    monkeypatch.setattr(cv, "on_disk", lambda: "nieuw")
    r = (await authed.get("/api/version")).json()
    assert r["herstart_api"] is True
    att = (await authed.get("/api/attention")).json()["items"]
    assert any(i["key"] == "herstart" and "API" in i["title"] for i in att)


def test_worker_vergelijkt_zijn_eigen_code(monkeypatch):
    monkeypatch.setattr(cv, "on_disk", lambda: "b")
    assert cv.worker_stale({"code": "a"}) and not cv.worker_stale({"code": "b"}) and not cv.worker_stale({})


def test_worker_op_een_andere_node_vergelijkt_de_inhoud(monkeypatch):
    """Bug audit (M3): another node built the same code at another moment: its file times differ, the content not."""
    from app.models import this_node

    monkeypatch.setattr(cv, "on_disk", lambda: "tijd-hier")
    monkeypatch.setattr(cv, "content_on_disk", lambda: "inhoud")
    hb = {"code": "tijd-daar", "node": "andere-node", "content": "inhoud"}
    assert not cv.worker_stale(hb)
    assert cv.worker_stale({**hb, "content": "oud"})
    assert not cv.worker_stale({"code": "tijd-daar", "node": "andere-node"})  # a worker from before this fix
    assert cv.worker_stale({**hb, "node": this_node()})  # on its own node the file times still count


def test_vlak_na_het_opstarten_van_de_machine(monkeypatch):
    """time.monotonic() telt vanaf de boot: de eerste 30 seconden was er nog geen vingerafdruk, en faalde Aandacht."""
    monkeypatch.setattr(cv, "_CACHE", {})
    monkeypatch.setattr(cv.time, "monotonic", lambda: 5.0)
    assert cv.on_disk() == cv.fingerprint() and cv.api_stale() is False
