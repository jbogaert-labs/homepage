"""Geheimen die in de check of de instellingen van een tegel stonden, versleuteld bewaren (security review, HP-08).

Drie soorten geheim stonden leesbaar in de JSON-kolommen check en config, en dus ook in elke revisie, elke back-up
van de database en in GET /api/layout:

- het eigen webhook-adres van een check (bij Discord en Slack IS het adres de sleutel),
- de SNMP-community,
- adressen met een sleutel erin, zoals de agenda-feeds van Sonarr en Radarr (?apikey=...) in config.

Die staan nu in het versleutelde veld secrets, onder gereserveerde sleutels:

    check.webhook       het webhook-adres
    check.community     de SNMP-community
    config.<sleutel>    de volledige waarde van config[<sleutel>] (tekst of lijst), met de sleutels erin

In check staat dan geen webhook of community meer, en in config de gemaskeerde vorm (?apikey=***). Naar de browser
gaat check.webhook als https://host/*** en de community als ***: een formulier dat die waarden ongewijzigd
terugstuurt, houdt het bewaarde geheim (zie take). Wie een nieuwe waarde intypt, vervangt het.

Alles wat een Service of ApiConnection bewaart, gaat door normalize() (een before_flush op de sessie, zie
install()): ook een import, een Kuma-back-up, ClusterForge of het terugzetten van een revisie. Waar het dashboard het
geheim echt nodig heeft (de check, de webhook, de integratie), voegt real_check/real_config/webhook_of het weer samen.
"""

from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session as OrmSession

from .masking import PATTERNS

MASK = "***"
WEBHOOK = "check.webhook"
COMMUNITY = "check.community"
CONFIG = "config."
RESERVED = ("check.", "config.")

# De patronen van masking.py voor een adres: gebruiker:wachtwoord@, ?token=, ?apikey=, ?key=, /api/push/<token>.
_URL_PATTERNS = [(rx, repl) for kind, rx, repl in PATTERNS if kind == "url"]


class MaskedValue(ValueError):
    """Een gemaskeerde waarde (***) die niet bij een bewaard geheim hoort: opnieuw intypen."""


def reserved(key: str) -> bool:
    return isinstance(key, str) and key.startswith(RESERVED)


def public_keys(secrets: dict) -> list[str]:
    """De sleutels die de gebruiker zelf ingaf (de rest beheert deze module)."""
    return sorted(k for k in secrets if not reserved(k))


def mask_text(text: str) -> str:
    for rx, repl in _URL_PATTERNS:
        text = rx.sub(repl, text)
    return text


def masked_webhook(url: str | None) -> str | None:
    """Wat de browser van een webhook ziet: het schema en de host, de rest ***."""
    if not url:
        return None
    try:
        parts = urlsplit(url)
    except ValueError:
        return MASK
    return f"{parts.scheme}://{parts.netloc}/{MASK}" if parts.scheme and parts.netloc else MASK


def _lines(value: Any) -> list[str] | None:
    if isinstance(value, str):
        return value.split("\n")
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return list(value)
    return None


def _join(original: Any, lines: list[str]) -> Any:
    return "\n".join(lines) if isinstance(original, str) else lines


def _masked_value(value: Any) -> Any:
    lines = _lines(value)
    return value if lines is None else _join(value, [mask_text(x) for x in lines])


def _resolve_config_value(key: str, value: Any, stored: Any) -> Any:
    """Gemaskeerde regels (uit het formulier of een export) terug naar het bewaarde origineel."""
    lines = _lines(value)
    if lines is None or not any(MASK in x for x in lines):
        return value
    originals = {mask_text(x): x for x in (_lines(stored) or []) if mask_text(x) != x}
    out = []
    for line in lines:
        if line in originals:
            out.append(originals[line])
        elif MASK in line and mask_text(line.replace(MASK, "x" * 8)) != line.replace(MASK, "x" * 8):
            # *** staat waar een sleutel hoort, maar bij geen bewaard adres: dat geheim kennen we niet.
            raise MaskedValue(f"{key}: typ de sleutel in dit adres opnieuw in ({line[:120]})")
        else:
            out.append(line)
    return _join(value, out)


def take(check: dict | None, config: dict | None, stored: dict) -> tuple[dict, dict, dict]:
    """Uit wat een formulier of import bewaart (check en config, eventueel met gemaskeerde waarden) de vorm voor de
    database maken. Geeft (check, config, geheimen) terug: de geheimen zijn de gereserveerde sleutels voor secrets,
    met wat al bewaard was waar het formulier de gemaskeerde vorm terugstuurde. MaskedValue als een gemaskeerde
    waarde bij geen enkel bewaard geheim hoort."""
    check, config = dict(check or {}), dict(config or {})
    inline: dict[str, Any] = {}
    hook = check.pop("webhook", None)
    if hook:
        old = stored.get(WEBHOOK)
        if old and hook == masked_webhook(old):
            inline[WEBHOOK] = old
        elif MASK in hook and hook.endswith("/" + MASK):
            raise MaskedValue("Webhook: typ het adres opnieuw in")
        else:
            inline[WEBHOOK] = hook
    community = check.pop("community", None)
    if community:
        if community == MASK:
            if not stored.get(COMMUNITY):
                raise MaskedValue("SNMP: typ de community opnieuw in")
            inline[COMMUNITY] = stored[COMMUNITY]
        else:
            inline[COMMUNITY] = community
    for key, value in list(config.items()):
        real = _resolve_config_value(key, value, stored.get(CONFIG + key))
        masked = _masked_value(real)
        if masked != real:
            inline[CONFIG + key] = real
        config[key] = masked
    return check, config, inline


def real_check(check: dict | None, secrets: dict) -> dict:
    """De check zoals ze uitgevoerd wordt: met de community (en het webhook-adres)."""
    check = dict(check or {})
    if secrets.get(WEBHOOK):
        check["webhook"] = secrets[WEBHOOK]
    if secrets.get(COMMUNITY):
        check["community"] = secrets[COMMUNITY]
    return check


def real_config(config: dict | None, secrets: dict) -> dict:
    """De instellingen met de sleutels erin, alleen waar de bewaarde vorm nog bij het geheim hoort."""
    config = dict(config or {})
    for key, value in list(config.items()):
        original = secrets.get(CONFIG + key)
        if original is not None and _masked_value(original) == value:
            config[key] = original
    return config


def check_out(check: dict | None, secrets: dict) -> dict:
    """De check voor de browser: de webhook als https://host/*** en de community als ***."""
    check = dict(check or {})
    if secrets.get(WEBHOOK):
        check["webhook"] = masked_webhook(secrets[WEBHOOK])
    elif check.get("webhook"):  # nog niet omgezet (een oude rij): ook dan niet tonen
        check["webhook"] = masked_webhook(check["webhook"])
    if secrets.get(COMMUNITY) or check.get("community"):
        check["community"] = MASK
    return check


def config_out(config: dict | None) -> dict:
    return {k: _masked_value(v) for k, v in (config or {}).items()}


def webhook_of(check: dict | None, secrets: dict) -> str | None:
    return secrets.get(WEBHOOK) or (check or {}).get("webhook") or None


def without_reserved(secrets: dict) -> dict:
    return {k: v for k, v in secrets.items() if not reserved(k)}


# --- bewaren -------------------------------------------------------------------------------------------------------

def split_row(check: dict | None, config: dict | None, secrets: dict, has_check: bool = True) -> tuple[dict, dict, dict]:
    """De vorm voor de database van één tegel (has_check) of API: (check, config, secrets), alles onversleuteld.
    Ook voor de migratie van bestaande rijen en revisies."""
    check, config = dict(check or {}), dict(config or {})
    try:
        new_check, new_config, inline = take(check, config, secrets)
    except MaskedValue:
        # Een gemaskeerde waarde zonder geheim (bv. uit een export): laten staan, dan werkt alleen die waarde niet.
        new_check, new_config, inline = check, config, {}
    # Wat al bewaard was en niet opnieuw meekwam, blijft (code die alleen check vervangt, raakt de webhook niet),
    # tenzij de check weg is of geen SNMP meer is, of de instelling er niet meer bij hoort.
    merged = {k: v for k, v in secrets.items() if not reserved(k)}
    if has_check and check.get("type"):
        if secrets.get(WEBHOOK):
            merged[WEBHOOK] = secrets[WEBHOOK]
        if secrets.get(COMMUNITY) and check.get("type") == "snmp":
            merged[COMMUNITY] = secrets[COMMUNITY]
    merged.update({k: v for k, v in secrets.items()
                   if k.startswith(CONFIG) and _masked_value(v) == new_config.get(k[len(CONFIG):])})
    merged.update(inline)
    return (new_check if has_check else check), new_config, merged


def has_loose(check: dict | None, config: dict | None) -> bool:
    """Staat er nog een geheim leesbaar in check of config?"""
    check = check or {}
    return bool(check.get("webhook") or check.get("community")) or any(
        _masked_value(v) != v for v in (config or {}).values())


def normalize(obj) -> None:
    """Een Service of ApiConnection in de vorm voor de database brengen (zie boven). Leest en schrijft secrets
    alleen als check, config of secrets veranderd is en er iets te verplaatsen of op te ruimen is."""
    from .models import Service
    from .security import decrypt_json, encrypt_json

    is_service = isinstance(obj, Service)
    state = inspect(obj)
    if state.persistent and not any(state.attrs[a].history.has_changes()
                                    for a in (("check", "config", "secrets") if is_service else ("config", "secrets"))):
        return
    check = obj.check if is_service else None
    loose = has_loose(check, obj.config)
    if not loose and not obj.secrets:
        return
    secrets = decrypt_json(obj.secrets) if obj.secrets else {}
    if not loose and not any(reserved(k) for k in secrets):
        return
    new_check, new_config, merged = split_row(check, obj.config, secrets, has_check=is_service)
    if is_service and new_check != (obj.check or {}):
        obj.check = new_check
    if new_config != (obj.config or {}):
        obj.config = new_config
    if merged != secrets:
        obj.secrets = encrypt_json(merged)


def forget_webhook(obj) -> None:
    """Het formulier stuurde geen webhook meer mee: de bewaarde weg."""
    _forget(obj, WEBHOOK)


def forget_community(obj) -> None:
    _forget(obj, COMMUNITY)


def _forget(obj, key: str) -> None:
    from .security import decrypt_json, encrypt_json

    if not obj.secrets:
        return
    secrets = decrypt_json(obj.secrets)
    if secrets.pop(key, None) is not None:
        obj.secrets = encrypt_json(secrets)


def _before_flush(session, _ctx, _instances) -> None:
    from .models import ApiConnection, Service

    for obj in list(session.new) + list(session.dirty):
        if isinstance(obj, (Service, ApiConnection)):
            normalize(obj)


def install() -> None:
    """Eén keer, bij het laden van de modellen: elke sessie normaliseert wat ze bewaart."""
    if not event.contains(OrmSession, "before_flush", _before_flush):
        event.listen(OrmSession, "before_flush", _before_flush)
