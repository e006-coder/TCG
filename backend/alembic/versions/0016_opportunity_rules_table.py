"""opportunity_rules: new table for the DB-driven Opportunity Engine thresholds
(no existing tables changed)

Revision ID: 0016_opportunity_rules
Revises: 0015_recommendation_weights
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0016_opportunity_rules"
down_revision: str | None = "0015_recommendation_weights"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "opportunity_rules",
        sa.Column("rule_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("opportunity_type", sa.String(50), nullable=False),
        sa.Column("threshold", sa.Numeric(10, 4), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("opportunity_type", name="uq_opportunity_rules_opportunity_type"),
    )


def downgrade() -> None:
    op.drop_table("opportunity_rules")
