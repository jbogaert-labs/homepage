"""Security review (HP-11): failed attempts on a password or 2FA code count across all processes and nodes. Rows in
limit_hits stand in for attempts that another node (or this one before a restart) recorded; the in-memory counter of
this process stays empty."""

from datetime import datetime, timedelta, timezone

import pyotp
import pytest
from sqlalchemy import func, select

from app import sharedlimits
from app.models import LimitHit
from app.security import limiter

from .conftest import PASSWORD
from .test_beveiliging import _client, _db, _login


@pytest.fixture(autouse=True)
def _aan(monkeypatch):
    monkeypatch.setattr(sharedlimits, "ON_SQLITE", True)


async def _seed(key: str, n: int, age: timedelta = timedelta(seconds=5)) -> None:
    agen, db = await _db()
    now = datetime.now(timezone.utc)
    db.add_all(LimitHit(key=key, at=now - age) for _ in range(n))
    await db.commit()
    await agen.aclose()


async def _count(key: str) -> int:
    agen, db = await _db()
    try:
        return (await db.execute(select(func.count()).select_from(LimitHit).where(LimitHit.key == key))).scalar_one()
    finally:
        await agen.aclose()


async def test_foute_wachtwoorden_tellen_per_gebruikersnaam_over_nodes(authed):
    await _seed("user:alex", 30)  # 5 x USER_FAILURE_FACTOR, from other nodes
    limiter.clear()
    c = _client("203.0.113.40")
    r = await _login(c, PASSWORD, pyotp.TOTP(authed.totp_secret).now())
    assert r.status_code == 429, r.text  # closed for new devices, also with the right password
    assert "user:alex" not in limiter._fails  # the refused attempt is not counted here
    await c.aclose()


async def test_oude_pogingen_tellen_niet(authed):
    await _seed("user:alex", 30, age=timedelta(hours=2))
    c = _client("203.0.113.41")
    r = await _login(c, PASSWORD)
    assert r.status_code == 200 and r.json().get("code_required"), r.text
    await c.aclose()


async def test_mislukte_pogingen_worden_gedeeld_en_gewist(authed):
    c = _client("203.0.113.42")
    assert (await _login(c, "fout-wachtwoord")).status_code == 401
    assert await _count("user:alex") == 1
    # A wrong 2FA code after the right password counts for the user's 2FA key.
    assert (await _login(c, PASSWORD, "000000")).status_code == 401
    assert await _count("totp:alex") == 1
    r = await _login(c, PASSWORD, pyotp.TOTP(authed.totp_secret).now())
    assert r.status_code == 200, r.text
    assert await _count("user:alex") == 0 and await _count("totp:alex") == 0
    await c.aclose()


async def test_2fa_code_dicht_over_nodes(authed):
    await _seed("totp:alex", 5)
    limiter.clear()
    c = _client("203.0.113.43")
    r = await _login(c, PASSWORD, pyotp.TOTP(authed.totp_secret).now())
    assert r.status_code == 429, r.text
    await c.aclose()


async def test_bevestigen_dicht_over_nodes(authed):
    agen, db = await _db()
    from app.models import Session
    sid = (await db.execute(select(Session.id))).scalars().first()
    await agen.aclose()
    await _seed(f"confirm:{sid}", 5)
    r = await authed.post("/api/auth/reauth", json={"code": pyotp.TOTP(authed.totp_secret).now()})
    assert r.status_code == 429, r.text


async def test_databasefout_laat_het_geheugen_beslissen(authed, monkeypatch):
    def broken(*a, **kw):
        raise RuntimeError("geen database")
    for name in ("select", "delete", "LimitHit"):
        monkeypatch.setattr(sharedlimits, name, broken)
    c = _client("203.0.113.44")
    assert (await _login(c, "fout-wachtwoord")).status_code == 401
    assert (await _login(c, PASSWORD)).json().get("code_required")
    await c.aclose()
