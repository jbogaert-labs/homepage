"""users.kleurmodus: donker, licht of volgens het systeem, per gebruiker

Leeg voor bestaande gebruikers: die houden de donkere weergave van voor de keuze bestond.

Revision ID: 0049
Revises: 0048
"""
import sqlalchemy as sa
from alembic import op

revision = '0049'
down_revision = '0048'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('kleurmodus', sa.String(8), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'kleurmodus')
