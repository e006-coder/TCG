"""analysis_runs: audit history of Analysis Orchestrator executions, linked
from recommendation_results and opportunity_alerts (no existing Engine or
Engine tables changed; only the API layer's own result-log tables from the
previous migration are extended).

Revision ID: 0018_analysis_runs
Revises: 0017_api_result_logs
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0018_analysis_runs"
down_revision: str | None = "0017_api_result_logs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "analysis_runs",
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("score", sa.Numeric(5, 2), nullable=False),
        sa.Column("confidence_score", sa.Numeric(5, 2), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_analysis_runs_card_id", "analysis_runs", ["card_id"])

    # recommendation_results / opportunity_alerts are currently empty in every
    # environment this has run against (verified before writing this migration),
    # so analysis_id can be added as NOT NULL without a backfill step.
    op.add_column(
        "recommendation_results",
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("analysis_runs.analysis_id"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_recommendation_results_analysis_id", "recommendation_results", ["analysis_id"]
    )

    op.add_column(
        "opportunity_alerts",
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("analysis_runs.analysis_id"),
            nullable=False,
        ),
    )
    op.create_index("ix_opportunity_alerts_analysis_id", "opportunity_alerts", ["analysis_id"])


def downgrade() -> None:
    op.drop_index("ix_opportunity_alerts_analysis_id", table_name="opportunity_alerts")
    op.drop_column("opportunity_alerts", "analysis_id")

    op.drop_index("ix_recommendation_results_analysis_id", table_name="recommendation_results")
    op.drop_column("recommendation_results", "analysis_id")

    op.drop_index("ix_analysis_runs_card_id", table_name="analysis_runs")
    op.drop_table("analysis_runs")
