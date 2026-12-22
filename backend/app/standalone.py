"""Werkt deze installatie met ClusterForge?

Een paar schermen gaan uit van een ClusterForge-cluster (de inventaris van externe diensten per app, de extra
metingen voor Brevo, TMDB, Anthropic en OpenSubtitles, de ClusterForge-stap op het welkomstscherm). Zonder
ClusterForge zijn die voor een nieuwe gebruiker vreemd; dan blijven ze verborgen.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import ApiConnection


def managed_by_clusterforge() -> bool:
    from .routers.overupdates import managed_by

    return managed_by() == "clusterforge"


async def clusterforge(db: AsyncSession) -> bool:
    """Beheerd door ClusterForge, of een ClusterForge-API in API-beheer."""
    if managed_by_clusterforge():
        return True
    row = (await db.execute(select(ApiConnection.id).where(ApiConnection.kind == "clusterforge").limit(1))).first()
    return row is not None
