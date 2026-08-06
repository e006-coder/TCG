"""recommendation_weights: new table for the DB-driven Recommendation Engine
scoring (no existing tables changed)

Revision ID: 0015_recommendation_weights
Revises: 0014_explain_logs_table
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0015_recommendation_weights"
down_revision: str | None = "0014_explain_logs_table"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "recommendation_weights",
        sa.Column("weight_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("metric_name", sa.String(50), nullable=False),
        sa.Column("max_points", sa.Numeric(5, 2), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("metric_name", name="uq_recommendation_weights_metric_name"),
    )


def downgrade() -> None:
    op.drop_table("recommendation_weights")
