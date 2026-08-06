"""card_update_pendings: holding table for CardMaster auto-update mismatches

Revision ID: 0004_card_update_pendings
Revises: 0003_market_prices_append_only
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004_card_update_pendings"
down_revision: str | None = "0003_market_prices_append_only"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "card_update_pendings",
        sa.Column("pending_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "candidate_card_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cards.card_id"),
            nullable=True,
        ),
        sa.Column(
            "series_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("series.series_id"),
            nullable=True,
        ),
        sa.Column("card_number", sa.String(50), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("rarity", sa.String(50), nullable=True),
        sa.Column("language", sa.String(20), nullable=False, server_default="ja"),
        sa.Column("release_date", sa.Date(), nullable=True),
        sa.Column("is_promo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_alt_art", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("source_provider", sa.String(50), nullable=True),
        sa.Column("reasons", postgresql.JSONB(), nullable=False),
        sa.Column("name_similarity", sa.Numeric(5, 2), nullable=True),
        sa.Column("raw_payload", postgresql.JSONB(), nullable=True),
        sa.Column("is_resolved", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index(
        "ix_card_update_pendings_candidate_card_id", "card_update_pendings", ["candidate_card_id"]
    )
    op.create_index("ix_card_update_pendings_series_id", "card_update_pendings", ["series_id"])


def downgrade() -> None:
    op.drop_table("card_update_pendings")
