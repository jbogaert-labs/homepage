"""Security review 20/12 (ZAP active scan): NUL in the input gave a 500 on PostgreSQL. Now a 422 before any route."""

from app.nulbytes import has_nul


def test_herkent_nul():
    assert has_nul(b'{"name": "a\\u0000b"}') and has_nul(b'{"name": "a\\U0000"}') and has_nul(b"a\x00b")
    assert has_nul(b'{"a": "\\\\\\u0000"}')  # an escaped backslash, then a real \u0000
    assert not has_nul(b'{"name": "a\\\\u0000b"}')  # the text \u0000 (escaped backslash): fine
    assert not has_nul(b'{"x": "\\u0001"}')


async def test_nul_geeft_422(authed):
    for r in (await authed.post("/api/pages", json={"name": "a\u0000b"}),
              await authed.post("/api/pages", content=b'{"name": "a\\u0000b"}',
                                headers={"Content-Type": "application/json"}),
              await authed.get("/api/configs/versions?item=%00"),
              await authed.get("/api/services/1%00")):
        assert r.status_code == 422, (r.request.url, r.status_code, r.text)
        assert "NUL" in r.json()["detail"]
    # Wat geen NUL heeft, werkt gewoon, ook de tekst \u0000 zelf.
    r = await authed.post("/api/pages", json={"name": "a\\u0000b"})
    assert r.status_code == 201, r.text
    names = [p["name"] for p in (await authed.get("/api/layout")).json()["pages"]]
    assert "a\\u0000b" in names


async def test_webhook_en_push_met_nul(authed):
    """Webhooks and push monitors are not refused: an alert or heartbeat from a script with odd output must count.
    They drop the NUL themselves."""
    src = (await authed.post("/api/webhooks", json={"name": "nul", "kind": "generic"})).json()
    for ctype in ("text/plain", "application/json", ""):
        body = b'{"title": "down\\u0000 x"}' if ctype == "application/json" else b"down\x00\nboom"
        r = await authed.post(f"/api/hooks/{src['token']}", content=body, headers={"Content-Type": ctype})
        assert r.status_code == 202, (ctype, r.text)
    titles = [n["title"] for n in (await authed.get("/api/notifications")).json()["items"] if n["title"].startswith("nul:")]
    assert titles and all("\x00" not in t for t in titles)
