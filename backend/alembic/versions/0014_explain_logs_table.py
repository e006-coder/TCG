"""explain_logs: new table to persist Explain Engine output for audit/reproducibility
(no existing tables changed)

Revision ID: 0014_explain_logs_table
Revises: 0013_confidence_weights_table
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0014_explain_logs_table"
down_revision: str | None = "0013_confidence_weights_table"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "explain_logs",
        sa.Column("explain_log_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "judge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("judge_histories.judge_id"),
            nullable=True,
        ),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("reasons", postgresql.JSONB(), nullable=False),
        sa.Column("risks", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_explain_logs_judge_id", "explain_logs", ["judge_id"])


def downgrade() -> None:
    op.drop_table("explain_logs")
