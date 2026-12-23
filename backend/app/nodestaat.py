"""Toestand in app_state die elke node over zichzelf schrijft: één rij per node, "<basis>:<node>" (databaseonderzoek
DB-17). Eerder deelden de nodes van een cluster één rij en bleef alleen over wie het laatst schreef: een stilgevallen
syslog-ontvanger of verloren logregels op een andere node vielen zo niet op."""

from datetime import datetime, timezone

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import AppState, this_node


def key(base: str, node: str | None = None) -> str:
    return f"{base}:{node or this_node()}"


async def drop_old(db: AsyncSession, base: str) -> None:
    """De gedeelde rij van een vorige versie weg: deze node heeft nu zijn eigen."""
    await db.execute(delete(AppState).where(AppState.key == base).execution_options(synchronize_session=False))


async def per_node(db: AsyncSession, base: str, now: datetime | None = None) -> dict[str, dict]:
    """{node: waarde}, op naam. Een node die zich lang niet meldde (nodesleutel.VERGETEN) telt niet meer mee, behalve
    als hij de laatste is die iets schreef. Is er nog geen rij per node (net bijgewerkt), dan de gedeelde rij van
    vroeger, onder de naam ""."""
    from .nodesleutel import _recent

    rows = (await db.execute(select(AppState.key, AppState.value).where(
        or_(AppState.key == base, AppState.key.startswith(base + ":", autoescape=True))))).all()
    found = {k[len(base) + 1:]: v for k, v in rows if isinstance(v, dict) and v.get("at")}
    old = found.pop("", None)
    if not found:
        return {"": old} if old else {}
    now = now or datetime.now(timezone.utc)
    last = max(found, key=lambda n: str(found[n]["at"]))
    return {n: v for n, v in sorted(found.items()) if n == last or _recent(v["at"], now)}


async def forget(db: AsyncSession, node: str, bases: tuple[str, ...]) -> bool:
    res = await db.execute(delete(AppState).where(AppState.key.in_([key(b, node) for b in bases]))
                           .execution_options(synchronize_session=False))
    return bool(res.rowcount)
