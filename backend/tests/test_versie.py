from datetime import timedelta

from app.config import get_settings
from app.models import User, utcnow

from .test_meldingen_onderhoud import _db


async def test_versie_en_gezien(authed, tmp_path, monkeypatch):
    f = tmp_path / "versie"
    monkeypatch.setattr(get_settings(), "version_file", f)
    v = (await authed.get("/api/version")).json()
    assert v["versie"] == "dev" and v["gezien"] is None and v["nieuw_account"] is True

    f.write_text("versie=v1.2.0\ncommit=abc123\nkanaal=stabiel\ndatum=2026-10-05T14:00:00+02:00\nonzin\n")
    agen, db = await _db()
    user = (await db.execute(User.__table__.select())).first()
    u = await db.get(User, user.id)
    u.created_at = utcnow() - timedelta(days=3)
    await db.commit()
    v = (await authed.get("/api/version")).json()
    assert (v["versie"], v["commit"], v["kanaal"]) == ("v1.2.0", "abc123", "stabiel") and v["nieuw_account"] is False

    assert (await authed.post("/api/version/seen", json={"id": "2026-10-05-afronden"})).status_code == 200
    assert (await authed.get("/api/version")).json()["gezien"] == "2026-10-05-afronden"
    assert (await authed.post("/api/version/seen", json={"id": ""})).status_code == 422
    await agen.aclose()


async def test_ping_zonder_login(client):
    assert (await client.get("/api/ping")).json() == {"ok": True}
    assert (await client.get("/api/version")).status_code == 401


def _git(tmp_path, sha):
    g = tmp_path / "git"
    (g / "refs" / "heads").mkdir(parents=True)
    (g / "HEAD").write_text("ref: refs/heads/main\n")
    (g / "refs" / "heads" / "main").write_text(sha + "\n")
    return g


def test_versie_zonder_bestand_uit_de_code(tmp_path, monkeypatch):
    """Testronde 13/12 nr. 9: onder ClusterForge staat /etc/homepage/versie alleen op één node."""
    from app.config import get_settings
    from app.routers import overupdates, versie
    monkeypatch.setattr(get_settings(), "version_file", tmp_path / "bestaat-niet")
    monkeypatch.setattr(overupdates, "_git_dir", lambda: _git(tmp_path, "a" * 40))
    v = versie.installed()
    assert v["versie"] == "aaaaaaa" and v["commit"] == "a" * 40


def test_versiebestand_oud_dan_wint_de_code(tmp_path, monkeypatch):
    from app.config import get_settings
    from app.routers import overupdates, versie
    f = tmp_path / "versie"
    f.write_text("versie=v0.9.0\ncommit=" + "b" * 40 + "\nkanaal=main\ndatum=2026-12-01\n")
    monkeypatch.setattr(get_settings(), "version_file", f)
    monkeypatch.setattr(overupdates, "_git_dir", lambda: _git(tmp_path, "c" * 40))
    v = versie.installed()
    assert v["commit"] == "c" * 40 and v["versie"] == "ccccccc" and v["kanaal"] == "main"
    # Zelfde commit: het versienummer uit het bestand blijft.
    monkeypatch.setattr(overupdates, "_git_dir", lambda: _git(tmp_path / "x", "b" * 40))
    assert versie.installed()["versie"] == "v0.9.0"


async def test_clusterforge_vlag(authed, monkeypatch):
    # G3/E7: zonder ClusterForge verbergt de UI de ClusterForge-stappen; met een ClusterForge-API of een door
    # ClusterForge beheerde installatie niet.
    from app.models import ApiConnection
    from app.routers import overupdates

    monkeypatch.setattr(overupdates, "CF_MARKERS", ())
    monkeypatch.setattr(get_settings(), "beheerd_door", "")
    v = (await authed.get("/api/version")).json()
    assert v["clusterforge"] is False and v["beheerd_door"] is None
    assert (await authed.get("/api/sleutels")).json()["clusterforge"] is False

    monkeypatch.setattr(get_settings(), "beheerd_door", "docker")
    assert (await authed.get("/api/version")).json()["beheerd_door"] == "docker"

    agen, db = await _db()
    db.add(ApiConnection(name="ClusterForge", kind="clusterforge", url="http://192.0.2.10:8080", config={}))
    await db.commit()
    assert (await authed.get("/api/version")).json()["clusterforge"] is True
    assert (await authed.get("/api/sleutels")).json()["clusterforge"] is True
    await agen.aclose()

    monkeypatch.setattr(get_settings(), "beheerd_door", "clusterforge")
    assert (await authed.get("/api/version")).json()["beheerd_door"] == "clusterforge"
