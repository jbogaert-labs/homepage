"""cron_jobs.extra.script weg: de inhoud van scripts die cronjobs aanroepen, niet meer bewaren

De scanner las die scripts als root en bewaarde de eerste 20.000 tekens, met de wachtwoorden en tokens die daar vaak in
staan, en gaf ze terug in de API (security review HP-03). Nu alleen nog het pad (script_path); de doelen haalt de
scanner er in het geheugen uit.

Revision ID: 0043
Revises: 0042
"""
import json

import sqlalchemy as sa
from alembic import op

revision = '0043'
down_revision = '0042'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        bind.execute(sa.text("UPDATE cron_jobs SET extra = extra - 'script' WHERE extra ? 'script'"))
        return
    for rid, extra in bind.execute(sa.text("SELECT id, extra FROM cron_jobs")).all():
        value = json.loads(extra) if isinstance(extra, str) else extra
        if isinstance(value, dict) and "script" in value:
            value.pop("script")
            bind.execute(sa.text("UPDATE cron_jobs SET extra = :e WHERE id = :i"), {"e": json.dumps(value), "i": rid})


def downgrade() -> None:
    pass
