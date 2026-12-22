"""Bugaudit 22/12 (H2): welke runs van een andere node van het dashboard nog lopen.

Manuele updates en de runs van een nieuwe service lopen in de API van één node. Een API die start, mag alleen zijn
eigen runs als onderbroken markeren: een run van een andere node loopt daar misschien nog. Die van een andere node
gelden pas als onderbroken als die node weg is: hij meldt zich niet meer (nodesleutel.py meldt elke node elk uur in
AppState "nodes"), of zijn API is herstart nadat de run begon (dan ruimde die node ze zelf op).
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from .models import AppState, this_node

# Elke node meldt zich elk uur: wie langer zwijgt, is weg.
SILENT = timedelta(hours=2, minutes=15)


def _dt(value) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def mine(node: str | None) -> bool:
    """Een run zonder node is van voor deze fix: die telt als eigen (zoals vroeger)."""
    return not node or node == this_node()


def gone(node: str, since, nodes: dict, now: datetime | None = None) -> bool:
    """Is de node van een run die sinds `since` loopt, er niet meer (of is zijn API intussen herstart)?"""
    now = now or datetime.now(timezone.utc)
    v = nodes.get(node)
    if not isinstance(v, dict):
        return True
    at = _dt(v.get("at"))
    if at is None or now - at > SILENT:
        return True
    started, begun = _dt(v.get("started")), _dt(since)
    return started is not None and begun is not None and started > begun


async def node_states(db: AsyncSession) -> dict:
    st = await db.get(AppState, "nodes")
    return dict(st.value) if st and isinstance(st.value, dict) else {}
