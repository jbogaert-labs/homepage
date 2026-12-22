"""Geheimen uit check en config naar het versleutelde veld secrets (security review, HP-08)

Het webhook-adres en de SNMP-community van een check, en adressen met een sleutel erin in de instellingen (zoals
?apikey= in agenda-feeds), stonden leesbaar in check en config: ook in elke revisie. Ze gaan nu naar secrets (zie
app/inlinesecrets.py), voor de tegels, de API's uit API-beheer en de bewaarde revisies. Een rij die niet te
ontsleutelen is (een andere secret.key), blijft zoals ze is: de app leest de oude vorm nog.

Terugdraaien zet niets terug: de geheimen blijven versleuteld, en de app van vóór deze versie leest ze dan niet. Wie
teruggaat, typt de webhook, community en sleutels in adressen opnieuw in.

Revision ID: 0047
Revises: 0046
"""
import logging

import sqlalchemy as sa
from alembic import op

revision = '0047'
down_revision = '0046'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")


def upgrade() -> None:
    from app import inlinesecrets
    from app.models import Json
    from app.security import decrypt_json, encrypt_json

    bind = op.get_bind()
    services = sa.table("services", sa.column("id", sa.Integer), sa.column("check", Json), sa.column("config", Json),
                        sa.column("secrets", sa.Text))
    apis = sa.table("api_connections", sa.column("id", sa.Integer), sa.column("config", Json),
                    sa.column("secrets", sa.Text))
    revisions = sa.table("revisions", sa.column("id", sa.Integer), sa.column("snapshot", Json))
    skipped = 0

    def convert(check, config, secrets_enc, has_check):
        """(check, config, secrets) in de nieuwe vorm, of None als er niets verandert of niet te ontsleutelen is."""
        nonlocal skipped
        if not inlinesecrets.has_loose(check, config):
            return None
        try:
            secrets = decrypt_json(secrets_enc) if secrets_enc else {}
            new_check, new_config, merged = inlinesecrets.split_row(check, config, secrets, has_check)
            return new_check, new_config, encrypt_json(merged) if merged else None
        except Exception:  # noqa: BLE001 - geen of een andere secret.key: deze rij overslaan
            skipped += 1
            return None

    for row in bind.execute(sa.select(services)).all():
        out = convert(row.check, row.config, row.secrets, True)
        if out:
            bind.execute(services.update().where(services.c.id == row.id)
                         .values(check=out[0], config=out[1], secrets=out[2]))
    for row in bind.execute(sa.select(apis)).all():
        out = convert(None, row.config, row.secrets, False)
        if out:
            bind.execute(apis.update().where(apis.c.id == row.id).values(config=out[1], secrets=out[2]))
    for row in bind.execute(sa.select(revisions)).all():
        snap, changed = row.snapshot or {}, False
        for page in snap.get("pages") or []:
            for group in page.get("groups") or []:
                for svc in group.get("services") or []:
                    out = convert(svc.get("check"), svc.get("config"), svc.get("secrets"), True)
                    if out:
                        svc["check"], svc["config"], svc["secrets"] = out
                        changed = True
        if changed:
            bind.execute(revisions.update().where(revisions.c.id == row.id).values(snapshot=snap))
    if skipped:
        log.warning("HP-08: %d rij(en) niet omgezet (secrets niet te ontsleutelen); de app leest de oude vorm nog",
                    skipped)


def downgrade() -> None:
    pass
