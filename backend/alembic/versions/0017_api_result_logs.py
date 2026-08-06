"""recommendation_results, opportunity_alerts: new tables for the API layer
to persist/serve GET /api/v1/recommendations and GET /api/v1/opportunities
(no existing tables changed)

Revision ID: 0017_api_result_logs
Revises: 0016_opportunity_rules
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0017_api_result_logs"
down_revision: str | None = "0016_opportunity_rules"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "recommendation_results",
        sa.Column("recommendation_result_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("score", sa.Numeric(5, 2), nullable=False),
        sa.Column("reasons", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_recommendation_results_card_id", "recommendation_results", ["card_id"])

    op.create_table(
        "opportunity_alerts",
        sa.Column("opportunity_alert_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("opportunity_type", sa.String(50), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("score", sa.Numeric(10, 4), nullable=False),
        sa.Column("reasons", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_opportunity_alerts_card_id", "opportunity_alerts", ["card_id"])
    op.create_index(
        "ix_opportunity_alerts_opportunity_type", "opportunity_alerts", ["opportunity_type"]
    )


def downgrade() -> None:
    op.drop_table("opportunity_alerts")
    op.drop_table("recommendation_results")
