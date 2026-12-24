"""Aanmelden via forward-auth van Authentik in NPM, ook thuis (testronde 30/11)."""

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.main import app
from app.models import AppState, AuditLog, Notification, Session

from .conftest import H
from .test_buitenaf import _db

USER = "X-authentik-username"


def _browser() -> AsyncClient:
    """Een andere browser op hetzelfde dashboard: eigen cookies."""
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=H)


async def _setup(authed, **extra):
    r = await authed.put("/api/auth/forward/settings", json={"enabled": True, **extra})
    assert r.status_code == 200, r.text
    return r.json()


async def test_aanmelden_met_geheim(authed):
    out = await _setup(authed, users={"akadmin": "alex"})
    secret = out["secret"]
    assert f'X-Homepage-Forward-Secret "{secret}"' in out["snippet"] and "$authentik_username" in out["snippet"]
    settings = (await authed.get("/api/auth/forward/settings")).json()
    assert settings["enabled"] and settings["has_secret"] and "secret" not in settings
    assert (await authed.get("/api/auth/oidc")).json()["forward"] is True

    authed.cookies.clear()
    assert (await authed.get("/api/layout")).status_code == 401
    # Zonder geheim (rechtstreeks op het VIP, of een vervalste header): niets.
    r = await authed.post("/api/auth/forward", headers={USER: "alex"})
    assert r.status_code == 403
    r = await authed.post("/api/auth/forward", headers={USER: "alex", "X-Homepage-Forward-Secret": "fout"})
    assert r.status_code == 403
    # Met geheim, naam via de koppeling akadmin → alex.
    r = await authed.post("/api/auth/forward", headers={USER: "akadmin", "X-Homepage-Forward-Secret": secret})
    assert r.status_code == 200, r.text
    assert r.json()["username"] == "alex"
    assert (await authed.get("/api/layout")).status_code == 200
    # Aangemeld, maar geen verse 2FA: een gevaarlijke actie vraagt nog de eigen code.
    agen, db = await _db()
    rows = (await db.execute(select(AuditLog.action, AuditLog.detail).where(AuditLog.action.in_(("login", "login_failed"))))).all()
    assert ("login", {"method": "forward", "authentik": "akadmin"}) in [(a, d) for a, d in rows]
    assert any(a == "login_failed" and d.get("reason") == "fout geheim" for a, d in rows)
    assert len((await db.execute(select(Session))).scalars().all()) >= 1
    await agen.aclose()


async def test_onbekende_naam_en_nieuw_geheim(authed):
    first = (await _setup(authed))["secret"]
    assert "secret" not in await _setup(authed)  # opnieuw bewaren: het geheim blijft
    second = (await _setup(authed, new_secret=True))["secret"]
    assert second != first
    authed.cookies.clear()
    r = await authed.post("/api/auth/forward", headers={USER: "alex", "X-Homepage-Forward-Secret": first})
    assert r.status_code == 403  # het oude geheim werkt niet meer
    first = second
    r = await authed.post("/api/auth/forward", headers={USER: "iemand", "X-Homepage-Forward-Secret": first})
    assert r.status_code == 403 and "iemand" in r.json()["detail"]
    r = await authed.post("/api/auth/forward", headers={"X-Homepage-Forward-Secret": first})
    assert r.status_code == 403


async def test_stukje_bij_een_eigen_header(authed):
    """Een andere header voor de naam (bv. de vaste ID bij Authentik): het stukje voor NPM haalt ook die uit het
    antwoord van Authentik (auth_request_set), zoals het blok van Authentik met $authentik_username doet, en niet uit
    het verzoek zelf ($http_...). tests/test_forward_auth_nginx.py test het stukje in een echte nginx."""
    out = await _setup(authed, user_header="X-authentik-uid", users={"abc123": "alex"})
    assert out["snippet"].splitlines() == [
        f'proxy_set_header X-Homepage-Forward-Secret "{out["secret"]}";',
        "auth_request_set $homepage_forward_user $upstream_http_x_authentik_uid;",
        "proxy_set_header X-authentik-uid $homepage_forward_user;",
        "proxy_set_header X-authentik-groups $authentik_groups;"]
    assert (await authed.get("/api/auth/forward/settings")).json()["user_header"] == "X-authentik-uid"
    # Het dashboard leest de naam uit de gekozen header, niet meer uit de standaardheader.
    async with _browser() as npm:
        h = {"X-Homepage-Forward-Secret": out["secret"]}
        assert (await npm.post("/api/auth/forward", headers={**h, USER: "abc123"})).status_code == 403
        r = await npm.post("/api/auth/forward", headers={**h, "X-authentik-uid": "abc123"})
        assert r.status_code == 200 and r.json()["username"] == "alex"
    # De standaardheader: zoals altijd uit $authentik_username.
    std = await _setup(authed, new_secret=True)
    assert std["snippet"].splitlines()[1:] == ["proxy_set_header X-authentik-username $authentik_username;",
                                               "proxy_set_header X-authentik-groups $authentik_groups;"]
    assert "$http_" not in out["snippet"] + std["snippet"]


async def test_andere_header_geeft_nieuw_geheim(authed):
    """Het stukje in NPM zet alleen de header waarvoor het gemaakt is. Kies je een andere header, dan komt er een nieuw
    geheim met het stukje voor die header, en werkt het oude niet meer: zo leest het dashboard nooit een header die
    het stukje in NPM niet zet. Dezelfde header anders gespeld is geen andere header."""
    first = await _setup(authed, users={"akadmin": "alex"})
    assert "secret" not in await _setup(authed, users={"akadmin": "alex"}, user_header="x-AUTHENTIK-username")
    other = await _setup(authed, users={"akadmin": "alex"}, user_header="X-authentik-uid")
    assert other["secret"] != first["secret"] and "$upstream_http_x_authentik_uid;" in other["snippet"]
    assert "secret" not in await _setup(authed, users={"akadmin": "alex"}, user_header="X-authentik-uid")
    async with _browser() as npm:
        r = await npm.post("/api/auth/forward", headers={"X-Homepage-Forward-Secret": first["secret"],
                                                         "X-authentik-uid": "akadmin"})
        assert r.status_code == 403 and (await npm.get("/api/layout")).status_code == 401
        r = await npm.post("/api/auth/forward", headers={"X-Homepage-Forward-Secret": other["secret"],
                                                         "X-authentik-uid": "akadmin"})
        assert r.status_code == 200, r.text
    # Terug naar de standaardheader: weer een nieuw geheim, en wie via het oude binnenkwam is afgemeld.
    back = await _setup(authed, users={"akadmin": "alex"})
    assert back["secret"] not in (first["secret"], other["secret"]) and back["sessions_revoked"] == 1
    agen, db = await _db()
    rows = (await db.execute(select(AuditLog.detail).where(AuditLog.action == "forward_auth_settings"))).scalars().all()
    assert [d["new_secret"] for d in rows] == [True, False, True, False, True]
    await agen.aclose()


async def test_twee_verschillende_namen_geweigerd(authed):
    """NPM geeft de naam één keer door. Komt de header met twee verschillende waarden binnen, dan is er een niet van
    Authentik, en telt geen van beide. Twee keer dezelfde is gewoon: het blok van Authentik en het stukje zetten hem
    allebei."""
    secret = (await _setup(authed, users={"akadmin": "alex"}))["secret"]
    authed.cookies.clear()
    h = [("X-Homepage-Forward-Secret", secret)]
    for names in (("akadmin", "mallory"), ("mallory", "akadmin")):
        r = await authed.post("/api/auth/forward", headers=[*h, *((USER, n) for n in names)])
        assert r.status_code == 403 and "twee verschillende" in r.json()["detail"], r.text
        assert (await authed.get("/api/layout")).status_code == 401
    agen, db = await _db()
    rows = (await db.execute(select(AuditLog.detail).where(AuditLog.action == "login_failed"))).scalars().all()
    assert [d.get("reason") for d in rows] == ["twee namen", "twee namen"]
    await agen.aclose()
    r = await authed.post("/api/auth/forward", headers=[*h, (USER, "akadmin"), (USER, " akadmin ")])
    assert r.status_code == 200 and r.json()["username"] == "alex", r.text


async def _staat(**wijzig):
    """De bewaarde instellingen van forward-auth rechtstreeks aanpassen (None haalt een sleutel weg)."""
    agen, db = await _db()
    st = await db.get(AppState, "forward_auth")
    st.value = {k: v for k, v in {**st.value, **wijzig}.items() if v is not None}
    await db.commit()
    await agen.aclose()


async def test_oud_stukje_bij_een_eigen_header(authed):
    """Een eigen header met een geheim van vóór forwardauth.SNIPPET_VERSION: het stukje dat daarbij hoort, haalt die
    header niet uit het antwoord van Authentik. Tot er een nieuw geheim is (met het stukje van nu) meldt forward-auth
    dan niemand aan, probeert het loginscherm het niet, en vraagt Aandacht erom. Met de standaardheader verandert er
    niets."""
    async def punten():
        items = (await authed.get("/api/attention")).json()["items"]
        return [i for i in items if i["key"] == "forward-stukje"]

    async def via_npm(secret, header):
        async with _browser() as npm:
            r = await npm.post("/api/auth/forward", headers={"X-Homepage-Forward-Secret": secret, header: "akadmin"})
            return r.status_code, r.json().get("detail", ""), (await npm.get("/api/layout")).status_code

    async def loginscherm_probeert():
        return (await authed.get("/api/auth/oidc")).json()["forward"]

    old = (await _setup(authed, user_header="X-authentik-uid", users={"akadmin": "alex"}))["secret"]
    assert not await punten() and (await via_npm(old, "X-authentik-uid"))[0] == 200  # het stukje van nu
    assert await loginscherm_probeert() is True
    await _staat(snippet=None)  # een geheim van een oudere versie
    code, detail, layout = await via_npm(old, "X-authentik-uid")
    assert code == 403 and "oudere versie" in detail and layout == 401
    assert await loginscherm_probeert() is False
    found = await punten()
    assert len(found) == 1 and found[0]["level"] == "warn" and "X-authentik-uid" in found[0]["text"]
    assert found[0]["fix"] == {"window": "security", "tab": "sso"}
    agen, db = await _db()
    rows = (await db.execute(select(AuditLog.detail).where(AuditLog.action == "login_failed"))).scalars().all()
    assert [d.get("reason") for d in rows] == ["oud stukje"]
    await agen.aclose()
    # Uit: geen punt. Met de standaardheader was het oude stukje al goed: geen punt, en aanmelden werkt.
    await _staat(enabled=False)
    assert not await punten()
    await _staat(enabled=True, user_header=USER)
    assert not await punten() and (await via_npm(old, USER))[0] == 200 and await loginscherm_probeert() is True
    # Bewaren met de eigen header geeft vanzelf een nieuw geheim met het stukje van nu; het oude geheim werkt niet meer.
    await _staat(user_header="X-authentik-uid")
    assert len(await punten()) == 1
    new = await _setup(authed, user_header="X-authentik-uid", users={"akadmin": "alex"})
    assert new["secret"] != old and "$upstream_http_x_authentik_uid;" in new["snippet"]
    assert not await punten() and await loginscherm_probeert() is True
    assert (await via_npm(old, "X-authentik-uid"))[0] == 403 and (await via_npm(new["secret"], "X-authentik-uid"))[0] == 200


async def test_uit_en_onbekend_account(authed):
    r = await authed.put("/api/auth/forward/settings", json={"enabled": True, "users": {"a": "bestaatniet"}})
    assert r.status_code == 422
    r = await authed.put("/api/auth/forward/settings", json={"enabled": False})
    assert r.status_code == 200
    authed.cookies.clear()
    r = await authed.post("/api/auth/forward", headers={USER: "alex", "X-Homepage-Forward-Secret": "x"})
    assert r.status_code == 404


async def test_groep_wordt_kijker(authed):
    """Ronde 1 nr. 4: een onbekende naam in een gekoppelde groep van Authentik meldt aan op dat account."""
    assert (await authed.post("/api/users", json={"username": "kijkers"})).status_code == 201
    r = await authed.put("/api/auth/forward/settings", json={"enabled": True, "groups": {"bestaatniet": "niemand"}})
    assert r.status_code == 422 and "niemand" in r.json()["detail"]
    out = await _setup(authed, users={"alex": "alex"}, groups={"homepage-kijkers": "kijkers", "homepage-admins": "alex"})
    secret = out["secret"]
    assert "X-authentik-groups $authentik_groups" in out["snippet"]
    assert (await authed.get("/api/auth/forward/settings")).json()["groups"]["homepage-kijkers"] == "kijkers"
    authed.cookies.clear()
    h = {"X-Homepage-Forward-Secret": secret}
    # Onbekende naam zonder gekoppelde groep: niets.
    r = await authed.post("/api/auth/forward", headers={**h, USER: "gast", "X-authentik-groups": "iets|anders"})
    assert r.status_code == 403
    # In de kijkersgroep: aangemeld als kijker, ook zonder 2FA op dat account (een kijker kan niets gevaarlijks).
    r = await authed.post("/api/auth/forward", headers={**h, USER: "gast", "X-authentik-groups": "Gebruikers|homepage-kijkers"})
    assert r.status_code == 200 and r.json()["username"] == "kijkers", r.text
    st = (await authed.get("/api/auth/state")).json()
    assert st["user"]["role"] == "kijker"
    # Ronde 4 nr. 1: de kijker komt echt binnen (vroeger "2FA vereist" op alles), zonder het scherm voor een nieuw
    # wachtwoord, en ziet zijn eigen sessies.
    assert st["mfa_ok"] is True and st["user"]["nieuw_wachtwoord"] is False
    assert (await authed.get("/api/layout")).status_code == 200
    assert (await authed.get("/api/overzicht", params={"delen": "status"})).status_code == 200
    sessions = (await authed.get("/api/auth/sessions")).json()
    assert [s["via_group"] for s in sessions if s["current"]] == ["homepage-kijkers"]
    assert (await authed.get("/api/apis")).status_code == 403
    authed.cookies.clear()
    # Een gekoppelde naam gaat voor de groep.
    r = await authed.post("/api/auth/forward", headers={**h, USER: "alex", "X-authentik-groups": "homepage-kijkers"})
    assert r.json()["username"] == "alex"


async def test_sessies_tonen_de_methode(authed):
    """Ronde 1 nr. 6: ⚿ → sessies zegt hoe elke sessie aanmeldde."""
    secret = (await _setup(authed, users={"alex": "alex"}))["secret"]
    assert {s["method"] for s in (await authed.get("/api/auth/sessions")).json()} == {"wachtwoord"}
    authed.cookies.clear()
    r = await authed.post("/api/auth/forward", headers={USER: "alex", "X-Homepage-Forward-Secret": secret})
    assert r.status_code == 200
    got = {s["method"] for s in (await authed.get("/api/auth/sessions")).json() if s["current"]}
    assert got == {"forward"}


async def test_afmelden_ook_bij_authentik(authed, monkeypatch):
    """Ronde 1 nr. 5: wie via Authentik binnenkwam, krijgt bij afmelden het afmeldadres van Authentik mee."""
    from app.routers import oidc as oidc_router

    secret = (await _setup(authed, users={"alex": "alex"}))["secret"]
    # Met wachtwoord: niets.
    r = await authed.post("/api/auth/logout")
    assert r.status_code == 200 and "authentik_logout" not in r.json()
    # Via forward-auth: de outpost op dezelfde host.
    authed.cookies.clear()
    r = await authed.post("/api/auth/forward", headers={USER: "alex", "X-Homepage-Forward-Secret": secret})
    assert r.status_code == 200
    r = await authed.post("/api/auth/logout")
    assert r.json()["authentik_logout"] == "/outpost.goauthentik.io/sign_out"
    # Via OIDC: het end_session_endpoint uit de discovery; lukt die niet, gewoon afmelden.
    agen, db = await _db()
    monkeypatch.setattr(oidc_router, "_settings", lambda db: _async({"enabled": True, "issuer": "https://auth", "client_id": "x"}))
    monkeypatch.setattr(oidc_router, "discovery", lambda c, i: _async({"end_session_endpoint": "https://auth/end-session/"}))
    assert await oidc_router.authentik_logout(db, "authentik") == "https://auth/end-session/"
    monkeypatch.setattr(oidc_router, "discovery", lambda c, i: _async({"end_session_endpoint": "javascript:alert(1)"}))
    assert await oidc_router.authentik_logout(db, "authentik") is None
    assert await oidc_router.authentik_logout(db, "wachtwoord") is None
    await agen.aclose()


async def _async(v):
    return v


async def test_groep_weg_sessies_weg(authed):
    """Ronde 3 nr. 1: haal je een groep weg (of wijst hij naar een ander account), dan zijn de sessies die via die
    groep binnenkwamen meteen ingetrokken. Andere sessies blijven."""
    import pyotp

    from .conftest import PASSWORD

    assert (await authed.post("/api/users", json={"username": "kijkers"})).status_code == 201
    secret = (await _setup(authed, users={"alex": "alex"}, groups={"Homepage-Kijkers": "kijkers"}))["secret"]
    h = {"X-Homepage-Forward-Secret": secret}
    authed.cookies.clear()
    assert (await authed.post("/api/auth/forward", headers={**h, USER: "gast", "X-authentik-groups": "homepage-kijkers"})
            ).json()["username"] == "kijkers"
    viewer = authed.cookies.get("hp_session")
    authed.cookies.clear()
    assert (await authed.post("/api/auth/forward", headers={**h, USER: "alex"})).json()["username"] == "alex"
    own = authed.cookies.get("hp_session")
    rows = (await authed.get("/api/auth/sessions")).json()
    assert next(s for s in rows if s["current"])["via_group"] is None

    # Opnieuw met wachtwoord en 2FA (instellingen vragen een verse 2FA) en de groep anders hoofdletters: blijft.
    authed.cookies.clear()
    r = await authed.post("/api/auth/login", json={"username": "alex", "password": PASSWORD,
                                                   "code": pyotp.TOTP(authed.totp_secret).now()})
    assert r.status_code == 200
    users = {"alex": "alex"}
    r = await authed.put("/api/auth/forward/settings",
                         json={"enabled": True, "users": users, "groups": {"homepage-kijkers": "kijkers"}})
    assert r.status_code == 200 and "sessions_revoked" not in r.json()
    # Weg: de kijker is afgemeld, alex (zonder groep) niet.
    r = await authed.put("/api/auth/forward/settings", json={"enabled": True, "users": users, "groups": {}})
    assert r.json()["sessions_revoked"] == 1
    agen, db = await _db()
    left = (await db.execute(select(Session))).scalars().all()
    assert left and all(s.via_group is None for s in left)
    log = (await db.execute(select(AuditLog).where(AuditLog.action == "forward_auth_settings")
                            .order_by(AuditLog.id.desc()))).scalars().first()
    assert log.detail["sessions_revoked"] == 1
    await agen.aclose()
    authed.cookies.set("hp_session", viewer)
    assert (await authed.get("/api/auth/state")).json()["user"] is None
    authed.cookies.set("hp_session", own)
    assert (await authed.get("/api/auth/state")).json()["user"]["username"] == "alex"



async def test_naam_weg_nieuw_geheim_of_uit_sessies_weg(authed):
    """Zoals een groep die weg is, en zoals ontkoppelen bij OIDC: haal je een naam weg (of wijst hij naar een ander
    account), maak je een nieuw geheim of zet je forward-auth uit, dan zijn de sessies die zo binnenkwamen meteen
    afgemeld. Een sessie met wachtwoord en 2FA blijft."""
    for naam in ("jan", "kijkers"):
        assert (await authed.post("/api/users", json={"username": naam})).status_code == 201
    users, groups = {"jan.authentik": "jan", "akadmin": "alex"}, {"homepage-kijkers": "kijkers"}
    secret = (await _setup(authed, users=users, groups=groups))["secret"]

    async def via(c, naam, groep=""):
        r = await c.post("/api/auth/forward", headers={"X-Homepage-Forward-Secret": secret, USER: naam,
                                                        "X-authentik-groups": groep})
        assert r.status_code == 200, r.text
        return r.json()["username"]

    async def wie(c):
        user = (await c.get("/api/auth/state")).json()["user"]
        return user and user["username"]

    async def bewaar(**extra):
        r = await authed.put("/api/auth/forward/settings",
                             json={"enabled": True, "users": users, "groups": groups, **extra})
        assert r.status_code == 200, r.text
        return r.json()

    async with _browser() as jan, _browser() as admin, _browser() as lid:
        assert await via(jan, "jan.authentik") == "jan"
        assert await via(admin, "akadmin") == "alex"
        assert await via(lid, "gast", "homepage-kijkers") == "kijkers"

        # Bewaren zonder iets te wijzigen: iedereen blijft.
        assert "sessions_revoked" not in await bewaar()
        assert (await wie(jan), await wie(admin), await wie(lid)) == ("jan", "alex", "kijkers")

        # Een naam weg: de sessies van dat account die zonder groep binnenkwamen.
        users = {"akadmin": "alex"}
        assert (await bewaar())["sessions_revoked"] == 1
        assert (await wie(jan), await wie(admin), await wie(lid)) == (None, "alex", "kijkers")

        # Een naam die naar een ander account wijst: de sessies van het vorige account.
        users = {"akadmin": "jan"}
        assert (await bewaar())["sessions_revoked"] == 1
        assert (await wie(admin), await wie(lid)) == (None, "kijkers")
        assert await via(jan, "akadmin") == "jan"

        # Een nieuw geheim: alles wat met het oude binnenkwam, ook via een groep.
        out = await bewaar(new_secret=True)
        assert out["sessions_revoked"] == 2 and out["secret"] != secret
        secret = out["secret"]
        assert (await wie(jan), await wie(lid)) == (None, None)

        # Uitzetten: ook dan, en een groep die tegelijk weg is telt niet dubbel.
        assert await via(jan, "akadmin") == "jan"
        assert await via(lid, "gast", "homepage-kijkers") == "kijkers"
        groups = {}
        assert (await bewaar(enabled=False))["sessions_revoked"] == 2
        assert (await wie(jan), await wie(lid)) == (None, None)

    assert await wie(authed) == "alex" and (await authed.get("/api/layout")).status_code == 200
    agen, db = await _db()
    log = (await db.execute(select(AuditLog).where(AuditLog.action == "forward_auth_settings")
                            .order_by(AuditLog.id.desc()))).scalars().first()
    assert log.detail["sessions_revoked"] == 2 and log.detail["enabled"] is False
    assert [s.method for s in (await db.execute(select(Session))).scalars()] == ["wachtwoord"]
    await agen.aclose()


async def test_eigen_sessie_via_forward_auth_blijft(authed):
    """Wie zelf via forward-auth binnen is en daar de instellingen wijzigt, blijft aangemeld (zoals bij ontkoppelen)."""
    import pyotp

    secret = (await _setup(authed, users={"akadmin": "alex"}))["secret"]
    h = {"X-Homepage-Forward-Secret": secret, USER: "akadmin"}
    async with _browser() as eigen, _browser() as ander:
        for c in (eigen, ander):
            assert (await c.post("/api/auth/forward", headers=h)).status_code == 200
        # De instellingen vragen een verse 2FA, ook met een sessie via Authentik.
        r = await eigen.post("/api/auth/reauth", json={"code": pyotp.TOTP(authed.totp_secret).now()})
        assert r.status_code == 200, r.text
        r = await eigen.put("/api/auth/forward/settings", json={"enabled": False})
        assert r.status_code == 200 and r.json()["sessions_revoked"] == 1, r.text
        assert (await eigen.get("/api/layout")).status_code == 200
        assert (await ander.get("/api/layout")).status_code == 401


async def test_kijker_met_wachtwoord_zonder_2fa(authed):
    """Ronde 4 nr. 1: alleen via Authentik mag een kijker zonder 2FA in het dashboard. Met het tijdelijke wachtwoord
    moet hij eerst een eigen wachtwoord en 2FA instellen, zoals altijd."""
    pw = (await authed.post("/api/users", json={"username": "kijkers"})).json()["password"]
    authed.cookies.clear()
    r = await authed.post("/api/auth/login", json={"username": "kijkers", "password": pw})
    assert r.status_code == 200 and r.json()["mfa_ok"] is False
    st = (await authed.get("/api/auth/state")).json()
    assert st["mfa_ok"] is False and st["user"]["nieuw_wachtwoord"] is True
    assert (await authed.get("/api/layout")).status_code == 401


async def test_groepslid_kiest_geen_wachtwoord_of_2fa(authed):
    """Een eigen wachtwoord en 2FA kies je na een login met het (tijdelijke) wachtwoord van het account, niet met een
    sessie via Authentik: op een gedeeld alleen-lezen account is dat elk lid van de groep."""
    import pyotp

    nieuw = "een-ander-lang-wachtwoord"
    pw = (await authed.post("/api/users", json={"username": "kijkers"})).json()["password"]
    secret = (await _setup(authed, groups={"homepage-kijkers": "kijkers"}))["secret"]
    h = {"X-Homepage-Forward-Secret": secret, USER: "gast", "X-authentik-groups": "homepage-kijkers"}
    authed.cookies.clear()
    assert (await authed.post("/api/auth/forward", headers=h)).json()["username"] == "kijkers"
    assert (await authed.get("/api/layout")).status_code == 200
    r = await authed.post("/api/auth/password/nieuw", json={"new": nieuw})
    assert r.status_code == 403 and "wachtwoord van dit account" in r.json()["detail"], r.text
    assert (await authed.get("/api/auth/totp/enroll")).status_code == 403
    assert (await authed.post("/api/auth/totp/enable", json={"code": "123456"})).status_code == 403
    assert (await authed.get("/api/layout")).status_code == 200  # de sessie zelf blijft gewoon werken

    # Het tijdelijke wachtwoord geldt nog. Wie daarmee inlogt, kiest wel een eigen wachtwoord.
    authed.cookies.clear()
    r = await authed.post("/api/auth/login", json={"username": "kijkers", "password": pw})
    assert r.status_code == 200 and r.json()["nieuw_wachtwoord"] is True, r.text
    assert (await authed.post("/api/auth/password/nieuw", json={"new": nieuw})).status_code == 200

    # Een eigen wachtwoord maar nog geen 2FA: ook dan stelt een sessie via Authentik ze niet in.
    authed.cookies.clear()
    assert (await authed.post("/api/auth/forward", headers=h)).status_code == 200
    assert (await authed.get("/api/auth/totp/enroll")).status_code == 403
    assert (await authed.post("/api/auth/totp/enable", json={"code": "123456"})).status_code == 403
    authed.cookies.clear()
    assert (await authed.post("/api/auth/login", json={"username": "kijkers", "password": nieuw})).status_code == 200
    totp = (await authed.get("/api/auth/totp/enroll")).json()["secret"]
    assert (await authed.post("/api/auth/totp/enable", json={"code": pyotp.TOTP(totp).now()})).status_code == 200
    assert (await authed.get("/api/layout")).status_code == 200


async def test_eerste_login_via_groep_geeft_melding(authed):
    """Ronde 4 nr. 3: de eerste keer dat iemand via een groep binnenkomt (per groep en naam bij Authentik), een
    melding met naam, groep en IP. De tweede keer niet meer; een andere naam in dezelfde groep wel."""
    assert (await authed.post("/api/users", json={"username": "kijkers"})).status_code == 201
    secret = (await _setup(authed, groups={"homepage-kijkers": "kijkers"}, users={"akadmin": "alex"}))["secret"]
    h = {"X-Homepage-Forward-Secret": secret}

    async def login(name, groups="homepage-kijkers"):
        authed.cookies.clear()
        r = await authed.post("/api/auth/forward", headers={**h, USER: name, "X-authentik-groups": groups})
        assert r.status_code == 200, r.text

    async def meldingen():
        agen, db = await _db()
        rows = (await db.execute(select(Notification).where(Notification.title == "Eerste login via een groep"))
                ).scalars().all()
        await agen.aclose()
        return [n.body for n in rows]

    await login("gast")
    first = await meldingen()
    assert len(first) == 1 and "gast" in first[0] and "homepage-kijkers" in first[0] and "kijkers" in first[0]
    await login("Gast")  # zelfde naam, andere hoofdletters
    assert len(await meldingen()) == 1
    await login("bezoeker")
    assert len(await meldingen()) == 2
    await login("akadmin", groups="")  # een gekoppelde naam, geen groep: geen melding
    assert len(await meldingen()) == 2


async def test_groep_logins_lijst_en_vergeten(authed):
    """Ronde 5 nr. 3: ⚿ → authentik toont wie via een groep binnenkwam; vergeten = de volgende keer weer een melding."""
    import pyotp

    from .conftest import PASSWORD

    assert (await authed.post("/api/users", json={"username": "kijkers"})).status_code == 201
    secret = (await _setup(authed, groups={"homepage-kijkers": "kijkers"}))["secret"]
    h = {"X-Homepage-Forward-Secret": secret}
    for name in ("gast", "bezoeker"):
        authed.cookies.clear()
        r = await authed.post("/api/auth/forward", headers={**h, USER: name, "X-authentik-groups": "homepage-kijkers"})
        assert r.status_code == 200
    # Als kijker: niet te zien.
    assert (await authed.get("/api/auth/groep-logins")).status_code == 403
    authed.cookies.clear()
    r = await authed.post("/api/auth/login", json={"username": "alex", "password": PASSWORD,
                                                   "code": pyotp.TOTP(authed.totp_secret).now()})
    assert r.status_code == 200
    rows = (await authed.get("/api/auth/groep-logins")).json()
    assert [(x["name"], x["group"], x["user"], x["via"]) for x in rows] == [
        ("bezoeker", "homepage-kijkers", "kijkers", "via NPM"), ("gast", "homepage-kijkers", "kijkers", "via NPM")]
    assert rows[0]["ip"] and rows[0]["at"]

    assert (await authed.delete("/api/auth/groep-logins", params={"key": "bestaat|niet"})).status_code == 404
    r = await authed.delete("/api/auth/groep-logins", params={"key": rows[1]["key"]})
    assert r.json() == {"vergeten": 1}
    assert [x["name"] for x in (await authed.get("/api/auth/groep-logins")).json()] == ["bezoeker"]

    async def meldingen():
        agen, db = await _db()
        n = len((await db.execute(select(Notification).where(Notification.title == "Eerste login via een groep"))
                 ).scalars().all())
        await agen.aclose()
        return n
    before = await meldingen()
    own = authed.cookies.get("hp_session")
    authed.cookies.clear()
    await authed.post("/api/auth/forward", headers={**h, USER: "gast", "X-authentik-groups": "homepage-kijkers"})
    assert await meldingen() == before + 1  # vergeten: weer een melding
    authed.cookies.set("hp_session", own)
    assert (await authed.delete("/api/auth/groep-logins")).json() == {"vergeten": 2}
    assert (await authed.get("/api/auth/groep-logins")).json() == []


async def test_sessieduur_via_groep(authed):
    """Ronde 6 nr. 2: een sessie via een groep kan korter gelden dan een gewone, en glijdt dan niet mee. Korter maken
    geldt ook voor wie al binnen is."""
    from datetime import datetime, timedelta, timezone

    assert (await authed.post("/api/users", json={"username": "kijkers"})).status_code == 201
    secret = (await _setup(authed, groups={"homepage-kijkers": "kijkers"}))["secret"]
    h = {"X-Homepage-Forward-Secret": secret, USER: "gast", "X-authentik-groups": "homepage-kijkers"}
    r = (await authed.get("/api/auth/groep-sessie")).json()
    assert r["dagen"] is None and r["standaard"] >= 1
    own = authed.cookies.get("hp_session")

    # Al binnen via de groep, met de gewone duur.
    authed.cookies.clear()
    assert (await authed.post("/api/auth/forward", headers=h)).status_code == 200
    before = authed.cookies.get("hp_session")
    authed.cookies.set("hp_session", own)
    assert (await authed.put("/api/auth/groep-sessie", json={"dagen": 0})).status_code == 422
    r = (await authed.put("/api/auth/groep-sessie", json={"dagen": 1})).json()
    assert r["dagen"] == 1 and r["ingekort"] == 1

    authed.cookies.clear()
    assert (await authed.post("/api/auth/forward", headers=h)).status_code == 200
    agen, db = await _db()
    rows = (await db.execute(select(Session).where(Session.via_group.is_not(None)))).scalars().all()
    now = datetime.now(timezone.utc)
    for s in rows:
        left = s.expires_at.replace(tzinfo=s.expires_at.tzinfo or timezone.utc) - now
        assert timedelta(hours=23) < left <= timedelta(days=1)
    mine = (await db.execute(select(Session).where(Session.via_group.is_(None)))).scalars().all()
    assert mine and all(s.expires_at.replace(tzinfo=s.expires_at.tzinfo or timezone.utc) - now > timedelta(days=2)
                        for s in mine)
    # Na 20 uur glijdt ze niet: een gewone sessie zou nu verlengd worden.
    for s in rows:
        s.expires_at = now + timedelta(hours=4)
    await db.commit()
    await agen.aclose()
    assert (await authed.get("/api/layout")).status_code == 200
    agen, db = await _db()
    for s in (await db.execute(select(Session).where(Session.via_group.is_not(None)))).scalars():
        assert s.expires_at.replace(tzinfo=s.expires_at.tzinfo or timezone.utc) - now < timedelta(hours=5)
    await agen.aclose()
    assert before  # de eerste sessie bestond
    # Als kijker niet te veranderen.
    assert (await authed.put("/api/auth/groep-sessie", json={"dagen": 30})).status_code == 403
