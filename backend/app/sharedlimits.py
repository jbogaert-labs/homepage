"""Tellers voor mislukte pogingen die alle processen en nodes delen (security review 20/12, HP-11).

security.LoginLimiter telt in het geheugen van één proces. Dat blijft de eerste, snelle grens: tellen en kijken
gebeurt daar zonder await, dus verzoeken tegelijk in hetzelfde proces zien elkaars poging. Met drie nodes (of na een
herstart) had een aanvaller zo wel drie keer (of telkens opnieuw) zijn pogingen. Daarom tellen de pogingen op een
geheim dat een mens kiest of overtypt hier ook, in de database:

- het wachtwoord per gebruikersnaam en per bekend toestel (inloggen; per IP telt het auditlog al, zie
  routers/auth.shared_failures),
- de 2FA-code per gebruiker na een juist wachtwoord,
- bevestigen (2FA opnieuw, wachtwoord wijzigen) per sessie, per IP en zonder login per gebruiker,
- herstelaanvragen per IP.

Niet hier, met opzet: API-tokens, push-adressen, het vernieuwgeheim van webpush en het forward-auth-geheim. Die maakt
het dashboard zelf met 256 bits toeval (secrets.token_urlsafe(32)): raden lukt niet, ook niet met drie keer zoveel
pogingen. Hun teller per proces houdt alleen ruis tegen, en een databasequery bij elk verzoek met een token zou
elke API-client vertragen. Ook niet: het eerste eigen wachtwoord na een herstel (wie dat kan, is al ingelogd met het
tijdelijke wachtwoord; de teller weert alleen herhalen van hetzelfde wachtwoord).

Alles gaat via de sessie van het verzoek: elk pad dat een mislukte poging telt, bewaart daarna (met de regel in het
auditlog), en een eigen sessie zou op SQLite wachten op de schrijfvergrendeling van het verzoek zelf. Lukt de
database even niet, dan blijft de teller in het geheugen gelden (niet dicht voor iedereen door een storing).
"""

import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .models import LimitHit

log = logging.getLogger("homepage.limits")

# SQLite draait altijd als één proces op één machine: daar is de teller in het geheugen al de hele waarheid, en een
# extra query midden in een verzoek kan er botsen met een ander verzoek op dezelfde verbinding (de tests). De tests
# van deze module zetten dit aan.
ON_SQLITE = False

# Ouder dan dit ruimen we op, hoogstens één keer per minuut per proces.
_CLEAN_EVERY = 60.0
_last_clean = 0.0


def _off(db: AsyncSession) -> bool:
    return not ON_SQLITE and db.bind.dialect.name == "sqlite"


def _since() -> datetime:
    return datetime.now(timezone.utc) - timedelta(minutes=get_settings().login_window_minutes)


async def blocked(db: AsyncSession, *keys: str, limit: int | None = None) -> bool:
    """Heeft een van de sleutels binnen het venster al limit (standaard login_max_failures) mislukte pogingen?"""
    if not keys or _off(db):
        return False
    limit = limit or get_settings().login_max_failures
    try:
        rows = (await db.execute(select(LimitHit.key, func.count()).where(
            LimitHit.key.in_(keys), LimitHit.at >= _since()).group_by(LimitHit.key))).all()
    except Exception as e:  # noqa: BLE001 - dan geldt alleen de teller in het geheugen
        log.warning("gedeelde teller niet gelezen: %s", type(e).__name__)
        return False
    return any(n >= limit for _, n in rows)


async def fail(db: AsyncSession, *keys: str) -> None:
    """Een mislukte poging voor elke sleutel. De aanroeper bewaart (commit)."""
    global _last_clean
    if not keys or _off(db):
        return
    now = time.monotonic()
    try:
        db.add_all(LimitHit(key=k[:160]) for k in keys)
        if now - _last_clean > _CLEAN_EVERY:
            _last_clean = now
            await db.execute(delete(LimitHit).where(LimitHit.at < _since()))
        await db.flush()
    except Exception as e:  # noqa: BLE001
        log.warning("gedeelde teller niet bijgewerkt: %s", type(e).__name__)


async def reset(db: AsyncSession, *keys: str) -> None:
    """Gelukt: de pogingen voor deze sleutels tellen niet meer. De aanroeper bewaart (commit)."""
    if not keys or _off(db):
        return
    try:
        await db.execute(delete(LimitHit).where(LimitHit.key.in_(keys)))
    except Exception as e:  # noqa: BLE001
        log.warning("gedeelde teller niet gewist: %s", type(e).__name__)
