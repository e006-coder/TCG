"""recommendation_results / opportunity_alerts: relax analysis_id to nullable
so batch Job Layer runs (not tied to a single Analysis Orchestrator execution)
can also persist results (no existing Engine changed; these are API-layer
result-log tables).

Revision ID: 0019_nullable_analysis_id
Revises: 0018_analysis_runs
Create Date: 2026-08-06

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0019_nullable_analysis_id"
down_revision: str | None = "0018_analysis_runs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("recommendation_results", "analysis_id", nullable=True)
    op.alter_column("opportunity_alerts", "analysis_id", nullable=True)


def downgrade() -> None:
    op.alter_column("opportunity_alerts", "analysis_id", nullable=False)
    op.alter_column("recommendation_results", "analysis_id", nullable=False)
