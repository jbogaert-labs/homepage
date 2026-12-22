"""Gedeelde teller voor mislukte pogingen (security review, HP-11)

Pogingen op een wachtwoord of 2FA-code tellen nu over alle processen en nodes samen (app/sharedlimits.py).

Revision ID: 0046
Revises: 0045
"""
import sqlalchemy as sa
from alembic import op

revision = '0046'
down_revision = '0045'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "limit_hits",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("key", sa.String(length=160), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_limit_hits_key_at", "limit_hits", ["key", "at"], unique=False)
    op.create_index(op.f("ix_limit_hits_at"), "limit_hits", ["at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_limit_hits_at"), table_name="limit_hits")
    op.drop_index("ix_limit_hits_key_at", table_name="limit_hits")
    op.drop_table("limit_hits")
