"""market_prices: add source_priority (Market Engine acquisition priority)

1=SNKRDUNK sold / 2=SNKRDUNK listing / 3=BIGWEB / 4+=future marketplaces.
market_prices is append-only (see 0003_market_prices_append_only) and is
currently empty in all environments this migration has run against, so this
column is added as NOT NULL without a backfill step.

Revision ID: 0010_market_source_priority
Revises: 0009_inv_status_org_scope
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0010_market_source_priority"
down_revision: str | None = "0009_inv_status_org_scope"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("market_prices", sa.Column("source_priority", sa.Integer(), nullable=False))
    op.create_index("ix_market_prices_source_priority", "market_prices", ["source_priority"])


def downgrade() -> None:
    op.drop_index("ix_market_prices_source_priority", table_name="market_prices")
    op.drop_column("market_prices", "source_priority")
