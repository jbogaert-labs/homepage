"""Huisstijl (22/12): kleurmodus per gebruiker, achtergrond aan/uit en welke uploads geweigerd worden."""
import pyotp  # noqa: F401 - zelfde fixtures als de andere tests
import pytest

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"\x00" * 64
GIF = b"GIF89a" + b"\x00" * 64
AVIF = b"\x00\x00\x00\x20ftypavif" + b"\x00" * 64
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
HTML_PNG = b"<html><body>\x89PNG</body></html>"
BIN = {"Content-Type": "application/octet-stream"}


async def test_kleurmodus_standaard_donker_en_per_gebruiker(authed):
    assert (await authed.get("/api/auth/state")).json()["user"]["kleurmodus"] == "donker"
    for m in ("licht", "systeem", "donker"):
        r = await authed.put("/api/auth/kleurmodus", json={"modus": m})
        assert r.status_code == 200 and r.json() == {"kleurmodus": m}
        assert (await authed.get("/api/auth/state")).json()["user"]["kleurmodus"] == m
    for bad in ("dark", "", "licht; drop", None):
        assert (await authed.put("/api/auth/kleurmodus", json={"modus": bad})).status_code == 422, bad


async def test_kijker_kiest_zijn_eigen_kleurmodus(authed):
    from .test_alleen_lezen import _kijker
    c, _ = await _kijker(authed)
    try:
        assert (await c.put("/api/auth/kleurmodus", json={"modus": "licht"})).status_code == 200
        assert (await c.get("/api/auth/state")).json()["user"]["kleurmodus"] == "licht"
    finally:
        await c.aclose()
    # de beheerder houdt zijn eigen keuze
    assert (await authed.get("/api/auth/state")).json()["user"]["kleurmodus"] == "donker"


@pytest.mark.parametrize("data", [SVG, GIF, AVIF, HTML_PNG, b"hallo"])
async def test_logo_weigert_andere_soorten(authed, data):
    assert (await authed.post("/api/huisstijl/logo", content=data, headers=BIN)).status_code == 415


@pytest.mark.parametrize("data", [SVG, GIF, AVIF, HTML_PNG, b"hallo"])
async def test_achtergrond_weigert_andere_soorten(authed, data):
    assert (await authed.post("/api/achtergrond/beeld", content=data, headers=BIN)).status_code == 415


async def test_png_jpeg_webp_mogen(authed):
    for data, mime in ((PNG, "image/png"), (JPG, "image/jpeg"), (WEBP, "image/webp")):
        r = await authed.post("/api/huisstijl/logo", content=data, headers=BIN)
        assert r.status_code == 200 and r.json()["logo"]["mime"] == mime
        r = await authed.post("/api/achtergrond/beeld", content=data, headers=BIN)
        assert r.status_code == 200 and r.json()["beeld"]["mime"] == mime


async def test_grootte_logo_1_mb_achtergrond_5_mb(authed):
    assert (await authed.post("/api/huisstijl/logo", content=PNG + b"x" * (1_000_000 - len(PNG)),
                              headers=BIN)).status_code == 200
    assert (await authed.post("/api/huisstijl/logo", content=PNG + b"x" * 1_000_000, headers=BIN)).status_code == 413
    assert (await authed.post("/api/achtergrond/beeld", content=JPG + b"x" * (5_000_000 - len(JPG)),
                              headers=BIN)).status_code == 200
    assert (await authed.post("/api/achtergrond/beeld", content=JPG + b"x" * 5_000_000, headers=BIN)).status_code == 413


async def test_achtergrond_uit_houdt_de_foto(authed):
    assert (await authed.get("/api/achtergrond")).json()["aan"] is True
    r = await authed.post("/api/achtergrond/beeld", content=PNG, headers=BIN)
    sha = r.json()["beeld"]["url"]
    r = await authed.put("/api/achtergrond", json={"aan": False, "effecten": True, "dimmen": 35, "vervagen": 0})
    assert r.status_code == 200 and r.json()["aan"] is False and r.json()["beeld"]["url"] == sha
    assert (await authed.get(sha)).status_code == 200
    r = await authed.put("/api/achtergrond", json={"aan": True, "effecten": True, "dimmen": 35, "vervagen": 0})
    assert r.json()["aan"] is True and r.json()["beeld"]["url"] == sha


def test_nginx_laat_een_achtergrond_van_5_mb_door():
    from pathlib import Path
    conf = (Path(__file__).resolve().parents[2] / "deploy" / "nginx.conf").read_text()
    assert "client_max_body_size 6m;" in conf
