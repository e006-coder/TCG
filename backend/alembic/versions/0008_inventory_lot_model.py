"""replace inventory/purchase_history/sales_history stubs with
Purchase -> PurchaseItem -> InventoryLot -> Sale, and add PriceSnapshot.

Revision ID: 0008_inventory_lot_model
Revises: 0007_auth_foundation
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0008_inventory_lot_model"
down_revision: str | None = "0007_auth_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- drop the old stub tables (never populated) ---
    op.drop_table("sales_history")
    op.drop_table("purchase_history")
    op.drop_table("inventory")

    # --- purchases ---
    op.create_table(
        "purchases",
        sa.Column("purchase_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
        sa.Column("supplier", sa.String(255), nullable=True),
        sa.Column("purchase_date", sa.Date(), nullable=False),
        sa.Column("total_amount", sa.Integer(), nullable=False),
        sa.Column("shipping_cost", sa.Integer(), nullable=True),
        sa.Column("memo", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_purchases_organization_id", "purchases", ["organization_id"])

    # --- purchase_items ---
    op.create_table(
        "purchase_items",
        sa.Column("purchase_item_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "purchase_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("purchases.purchase_id"),
            nullable=False,
        ),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("grade", sa.String(50), nullable=True),
        sa.Column("condition", sa.String(50), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Integer(), nullable=False),
        sa.Column("total_cost", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(50), nullable=True),
        sa.Column("snkrdunk_url", sa.Text(), nullable=True),
        sa.Column("bigweb_url", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_purchase_items_purchase_id", "purchase_items", ["purchase_id"])
    op.create_index("ix_purchase_items_card_id", "purchase_items", ["card_id"])

    # --- inventory_lots ---
    op.create_table(
        "inventory_lots",
        sa.Column("lot_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "purchase_item_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("purchase_items.purchase_item_id"),
            nullable=False,
        ),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("grade", sa.String(50), nullable=True),
        sa.Column("condition", sa.String(50), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("remaining_quantity", sa.Integer(), nullable=False),
        sa.Column("purchase_price", sa.Integer(), nullable=False),
        sa.Column("current_price", sa.Integer(), nullable=True),
        sa.Column("estimated_profit", sa.Integer(), nullable=True),
        sa.Column("estimated_roi", sa.Numeric(5, 2), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_inventory_lots_purchase_item_id", "inventory_lots", ["purchase_item_id"])
    op.create_index("ix_inventory_lots_card_id", "inventory_lots", ["card_id"])

    # --- sales ---
    op.create_table(
        "sales",
        sa.Column("sale_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "lot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("inventory_lots.lot_id"),
            nullable=False,
        ),
        sa.Column(
            "marketplace_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("marketplaces.marketplace_id"),
            nullable=False,
        ),
        sa.Column("sold_price", sa.Integer(), nullable=False),
        sa.Column("fee", sa.Integer(), nullable=True),
        sa.Column("shipping_cost", sa.Integer(), nullable=True),
        sa.Column("net_profit", sa.Integer(), nullable=False),
        sa.Column("sold_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("buyer_type", sa.String(50), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_sales_lot_id", "sales", ["lot_id"])
    op.create_index("ix_sales_marketplace_id", "sales", ["marketplace_id"])

    # --- price_snapshots ---
    op.create_table(
        "price_snapshots",
        sa.Column("snapshot_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "judge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("judge_histories.judge_id"),
            nullable=False,
        ),
        sa.Column(
            "marketplace_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("marketplaces.marketplace_id"),
            nullable=False,
        ),
        sa.Column("sold_price", sa.Integer(), nullable=True),
        sa.Column("listing_price", sa.Integer(), nullable=True),
        sa.Column("listing_count", sa.Integer(), nullable=True),
        sa.Column("market_score", sa.Numeric(5, 2), nullable=True),
        sa.Column("confidence", sa.Numeric(5, 2), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_price_snapshots_judge_id", "price_snapshots", ["judge_id"])
    op.create_index("ix_price_snapshots_marketplace_id", "price_snapshots", ["marketplace_id"])


def downgrade() -> None:
    op.drop_table("price_snapshots")
    op.drop_table("sales")
    op.drop_table("inventory_lots")
    op.drop_table("purchase_items")
    op.drop_table("purchases")

    op.create_table(
        "inventory",
        sa.Column("inventory_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_table(
        "purchase_history",
        sa.Column("purchase_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_table(
        "sales_history",
        sa.Column("sale_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
