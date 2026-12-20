"""runbook_runs.node: op welke node van het dashboard een run loopt

Een run loopt in de API van één node. Met drie nodes achter één VIP zag een andere node die run als "niet in dit
proces" en zette ze op "onderbroken" terwijl ze nog liep. Met de node erbij kijkt elke node alleen naar zijn eigen runs
(en naar runs van een andere node die al veel langer lopen dan ze kunnen). Oude runs blijven leeg en tellen als eigen.

Revision ID: 0042
Revises: 0041
"""
import sqlalchemy as sa
from alembic import op

revision = '0042'
down_revision = '0041'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('runbook_runs', sa.Column('node', sa.String(64), nullable=True))


def downgrade() -> None:
    op.drop_column('runbook_runs', 'node')
