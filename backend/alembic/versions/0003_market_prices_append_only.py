"""market_prices: enforce append-only (block UPDATE/DELETE via trigger)

market_prices is a price history table used for future chart generation and
AI analysis. Rows must never be modified or removed after insertion; a new
price observation is always a new row. This is enforced at the database
level so that no application code path (including bugs) can violate it.

Revision ID: 0003_market_prices_append_only
Revises: 0002_card_images_storage_fields
Create Date: 2026-08-06

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003_market_prices_append_only"
down_revision: str | None = "0002_card_images_storage_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_market_prices_update_delete()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION
                'market_prices is an append-only history table: % is not allowed. Insert a new row instead.',
                TG_OP;
        END;
        $$ LANGUAGE plpgsql;
        """)
    op.execute("""
        CREATE TRIGGER trg_market_prices_no_update
        BEFORE UPDATE ON market_prices
        FOR EACH ROW EXECUTE FUNCTION prevent_market_prices_update_delete();
        """)
    op.execute("""
        CREATE TRIGGER trg_market_prices_no_delete
        BEFORE DELETE ON market_prices
        FOR EACH ROW EXECUTE FUNCTION prevent_market_prices_update_delete();
        """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_market_prices_no_delete ON market_prices;")
    op.execute("DROP TRIGGER IF EXISTS trg_market_prices_no_update ON market_prices;")
    op.execute("DROP FUNCTION IF EXISTS prevent_market_prices_update_delete();")
