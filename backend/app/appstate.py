"""Veel sleutels uit app_state in één vraag (databaseonderzoek DB-15). Het overzicht en Aandacht lezen er tientallen, elk
met een eigen vraag; staat de database op een andere machine, dan telt de vertraging van het netwerk telkens mee.

preload() leest ze vooraf en houdt ze vast in de sessie: db.get(AppState, sleutel) vindt ze daarna zonder vraag. Een
sleutel die hier niet bij staat, werkt gewoon (met een eigen vraag). Sleutels die hetzelfde verzoek ook schrijft, horen
er niet bij: die leest de code zelf, vlak voor het schrijven."""

from collections.abc import Iterable

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import AppState

ROWS = "app_state_rows"
MISSING = "app_state_missing"


async def preload(db: AsyncSession, keys: Iterable[str], prefixes: Iterable[str] = ()) -> None:
    keys = set(keys)
    rows = (await db.execute(
        select(AppState).where(or_(AppState.key.in_(sorted(keys)), *(AppState.key.startswith(p, autoescape=True) for p in prefixes)))
        .execution_options(populate_existing=True))).scalars().all()
    # De sessie zelf houdt rijen maar zwak vast: zonder deze verwijzing zijn ze meteen weer weg.
    db.info[ROWS] = rows
    db.info[MISSING] = keys - {r.key for r in rows}


def release(db: AsyncSession) -> None:
    """Loslaten wat preload() vasthield. Een sessie die daarna nog leeft (de worker), leest dan weer uit de database en
    niet uit wat er bij het begin stond."""
    db.info.pop(ROWS, None)
    db.info.pop(MISSING, None)


async def value(db: AsyncSession, key: str) -> dict:
    """De waarde van een sleutel, of {}. Weet preload() al dat hij er niet is, dan ook geen vraag."""
    if key in db.info.get(MISSING, ()):
        return {}
    st = await db.get(AppState, key)
    return dict(st.value or {}) if st else {}
