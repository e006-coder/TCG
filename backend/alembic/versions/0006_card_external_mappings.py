"""cards.external_id + card_external_mappings (1 card : N external services)

Revision ID: 0006_card_external_mappings
Revises: 0005_search_pg_trgm_fts
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006_card_external_mappings"
down_revision: str | None = "0005_search_pg_trgm_fts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("cards", sa.Column("external_id", sa.String(100), nullable=True))
    op.create_index("ix_cards_external_id", "cards", ["external_id"])

    op.create_table(
        "card_external_mappings",
        sa.Column("mapping_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("external_card_id", sa.String(255), nullable=False),
        sa.Column("external_url", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint(
            "provider",
            "external_card_id",
            name="uq_card_external_mappings_provider_external_card_id",
        ),
    )
    op.create_index("ix_card_external_mappings_card_id", "card_external_mappings", ["card_id"])


def downgrade() -> None:
    op.drop_table("card_external_mappings")
    op.drop_index("ix_cards_external_id", table_name="cards")
    op.drop_column("cards", "external_id")
