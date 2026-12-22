"""Experimentele plugins op een nieuwe installatie standaard uit; een bestaande installatie houdt ze aan

Nakijkronde 22/12 (E2): een verse installatie sprak meteen feeds, CT-logs en Shodan aan zonder dat iemand iets instelde.
De standaard voor de experimentele plugins is nu uit (app/plugins.default). Waar al een account bestaat, zet deze
migratie elke experimentele plugin die nog nooit aan- of uitgezet werd uitdrukkelijk aan, zodat er na de update niets
verdwijnt.

Revision ID: 0044
Revises: 0043
"""
import json
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = '0044'
down_revision = '0043'
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(JSONB(), "postgresql")
# Zoals app/plugins.EXPERIMENTAL op het moment van deze migratie.
EXPERIMENTAL = ("cloudapps", "zoeken", "wan", "ipreputatie", "cveradar", "dreiging", "certdomein", "bans", "sleutels")


def upgrade() -> None:
    bind = op.get_bind()
    if not bind.execute(sa.text("SELECT 1 FROM users LIMIT 1")).first():
        return  # nieuwe installatie: de nieuwe standaard
    row = bind.execute(sa.text("SELECT value FROM app_state WHERE key = 'plugins'")).first()
    value = (json.loads(row[0]) if isinstance(row[0], str) else row[0]) if row else {}
    value = dict(value or {})
    missing = [k for k in EXPERIMENTAL if k not in value]
    if not missing:
        return
    value.update(dict.fromkeys(missing, True))
    state = sa.table("app_state", sa.column("key", sa.String), sa.column("value", JSON),
                     sa.column("updated_at", sa.DateTime(timezone=True)))
    now = datetime.now(timezone.utc)
    if row:
        bind.execute(state.update().where(state.c.key == "plugins").values(value=value, updated_at=now))
    else:
        bind.execute(state.insert().values(key="plugins", value=value, updated_at=now))


def downgrade() -> None:
    pass
