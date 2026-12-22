"""Wat een bezoeker zonder login mag (security review 20/12, HP-02).

Zonder login (zonderlogin.py) krijgt een toestel thuis een vluchtige sessie van de eerste beheerder. Die sessie is
bedoeld om het dashboard te BEKIJKEN: tegels, status, tijdlijn, gezondheid, meldingen. Ze mag dus alleen de
GET-routes hieronder, plus de taal kiezen en "wat is er nieuw" wegklikken. Al de rest (geheimen, export, audit,
SSH-hosts, cronjobs, logs, configuraties, scans, instellingen, API-proefcalls en elke wijziging) vraagt een echte
login: de server antwoordt "reauth_required" en het dashboard toont het inlogvenster (ReauthDialog).

De lijst is wat mag, niet wat niet mag: een nieuwe route staat dicht tot iemand ze hier bewust toevoegt.
tests/test_zonderlogin_lezen.py dwingt af dat elke GET-route een keuze kreeg (hier of in die test bij DICHT).
Een echte sessie (ook met het kenmerk zonder_login) en een API-token vallen hier niet onder.
"""

DENIED = "reauth_required"

# Paden zoals FastAPI ze kent (met {parameter}), niet de ingevulde.
LEZEN = frozenset({
    "/api/layout", "/api/overzicht", "/api/status", "/api/version", "/api/plugins", "/api/favorieten",
    "/api/services/{service_id}", "/api/services/{service_id}/history", "/api/services/{service_id}/history.csv",
    "/api/services/{sid}/incidents", "/api/services/{service_id}/integration", "/api/services/{pid}/containers",
    "/api/services/{service_id}/zabbix", "/api/integrations", "/api/widgets",
    "/api/notifications", "/api/notifications/{notification_id}", "/api/attention", "/api/timeline", "/api/report",
    "/api/capacity", "/api/capacity/nightly", "/api/health", "/api/health/summary", "/api/health/temps",
    "/api/updates", "/api/updates/plans", "/api/updates/runs", "/api/updates/runs/{run_id}",
    "/api/network", "/api/network/ports", "/api/power", "/api/devices", "/api/netmap", "/api/cluster",
    "/api/maintenance/windows", "/api/backups", "/api/outside", "/api/buitencheck", "/api/exposure",
    "/api/wan", "/api/ipreputatie", "/api/cveradar", "/api/dreiging", "/api/certdomein", "/api/bans",
    "/api/achtergrond", "/api/achtergrond/beeld/{sha}", "/api/thema", "/api/huisstijl", "/api/huisstijl/logo/{sha}",
    "/api/widgetrij", "/api/zoeken", "/api/zoekmachine", "/api/klokweer", "/api/klokweer/zoek",
    "/api/webpush/key", "/api/over",
})
# Wijzigingen die alleen dit toestel of de weergave raken. /api/auth/reauth antwoordt zonder login zelf
# "login_required", zodat ReauthDialog om wachtwoord en code vraagt (routers/auth.reauth). Aanmelden en de functies
# van buitenaf mogen zonder login alleen strenger (routers/outside: losser zetten weigert de route zelf).
SCHRIJVEN = frozenset({("PUT", "/api/taal"), ("POST", "/api/version/seen"), ("POST", "/api/auth/reauth"),
                       ("PUT", "/api/outside/aanmelden"), ("PUT", "/api/outside/features/{key}")})


# Antwoorden zonder iets geheims, die door te maskeren stuk zouden gaan (een CSS-variabele met "token" in de naam) of
# tekst van een openbare zoekmachine zijn. De rest gaat zonder login door masking.mask_view (i18n.TaalJSONResponse).
NIET_MASKEREN = frozenset({"/api/thema", "/api/huisstijl", "/api/achtergrond", "/api/plugins", "/api/version",
                           "/api/integrations", "/api/webpush/key", "/api/zoeken", "/api/over"})


def allowed(method: str, route_path: str | None) -> bool:
    if route_path is None:
        return False
    if method == "GET":
        return route_path in LEZEN
    return (method, route_path) in SCHRIJVEN


def is_transient(sess) -> bool:
    """De vluchtige sessie zonder login (zonderlogin.transient), niet een API-token (ook vluchtig) of een echte
    sessie."""
    return (bool(getattr(sess, "vluchtig", False)) and bool(getattr(sess, "zonder_login", False))
            and not getattr(sess, "api_token", False))
