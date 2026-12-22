"""update_runs.node: op welke node van het dashboard een manuele update loopt

Een manuele update loopt in de API van één node. Elke API die startte, zette alle manuele runs die nog niet klaar
waren op "onderbroken", ook die op een andere node nog liepen. Met de node erbij ruimt elke node alleen zijn eigen
runs op (en die van een node die weg is). Oude runs blijven leeg en tellen als eigen, zoals runbook_runs in 0042.

Revision ID: 0048
Revises: 0047
"""
import sqlalchemy as sa
from alembic import op

revision = '0048'
down_revision = '0047'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('update_runs', sa.Column('node', sa.String(64), nullable=True))


def downgrade() -> None:
    op.drop_column('update_runs', 'node')
