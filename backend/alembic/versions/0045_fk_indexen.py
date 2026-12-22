"""Indexen op zes verwijzingen die er nog geen hadden

Nakijkronde 22/12 (S7): een gebruiker, tegel, melding of SSH-sleutel verwijderen liet PostgreSQL de hele tabel ernaast
doorlopen (ON DELETE SET NULL / CASCADE). Kleine tabellen, dus weinig effect, maar het hoort zo.

Revision ID: 0045
Revises: 0044
"""
from alembic import op

revision = '0045'
down_revision = '0044'
branch_labels = None
depends_on = None

INDEXEN = (("revisions", "user_id"), ("update_runs", "user_id"), ("runbook_runs", "user_id"),
           ("webhook_sources", "service_id"), ("push_queue", "notification_id"), ("ssh_hosts", "key_id"))


def upgrade() -> None:
    for table, column in INDEXEN:
        op.create_index(op.f(f"ix_{table}_{column}"), table, [column], unique=False)


def downgrade() -> None:
    for table, column in INDEXEN:
        op.drop_index(op.f(f"ix_{table}_{column}"), table_name=table)
