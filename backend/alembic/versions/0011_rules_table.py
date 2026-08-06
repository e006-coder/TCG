"""rules: new table for the DB-driven Rule Engine (no existing tables changed)

Revision ID: 0011_rules_table
Revises: 0010_market_source_priority
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0011_rules_table"
down_revision: str | None = "0010_market_source_priority"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rules",
        sa.Column("rule_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("rule_name", sa.String(100), nullable=False),
        sa.Column("condition_type", sa.String(50), nullable=False),
        sa.Column("threshold", sa.Numeric(10, 2), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("rule_name", name="uq_rules_rule_name"),
    )
    op.create_index("ix_rules_is_enabled_priority", "rules", ["is_enabled", "priority"])


def downgrade() -> None:
    op.drop_table("rules")
