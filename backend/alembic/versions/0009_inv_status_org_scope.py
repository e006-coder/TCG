"""purchases.user_id, organization_id on purchase_items/inventory_lots/sales/
price_snapshots, inventory_statuses master table (replaces InventoryLot.status),
and additional PurchaseItem columns for staff/SaaS/grading/channel tracking.

Revision ID: 0009_inv_status_org_scope
Revises: 0008_inventory_lot_model
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0009_inv_status_org_scope"
down_revision: str | None = "0008_inventory_lot_model"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- purchases: user_id ---
    op.add_column(
        "purchases",
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False
        ),
    )
    op.create_index("ix_purchases_user_id", "purchases", ["user_id"])

    # --- organization_id on purchase_items / inventory_lots / sales / price_snapshots ---
    for table in ("purchase_items", "inventory_lots", "sales", "price_snapshots"):
        op.add_column(
            table,
            sa.Column(
                "organization_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("organizations.organization_id"),
                nullable=False,
            ),
        )
        op.create_index(f"ix_{table}_organization_id", table, ["organization_id"])

    # --- purchase_items: additional columns ---
    op.add_column("purchase_items", sa.Column("serial_number", sa.String(100), nullable=True))
    op.add_column("purchase_items", sa.Column("psa_cert_no", sa.String(50), nullable=True))
    op.add_column("purchase_items", sa.Column("barcode", sa.String(100), nullable=True))
    op.add_column("purchase_items", sa.Column("purchase_source", sa.String(50), nullable=True))
    op.add_column("purchase_items", sa.Column("seller_name", sa.String(255), nullable=True))
    op.add_column("purchase_items", sa.Column("seller_id", sa.String(100), nullable=True))
    op.add_column("purchase_items", sa.Column("purchase_method", sa.String(50), nullable=True))
    op.add_column("purchase_items", sa.Column("invoice_no", sa.String(100), nullable=True))
    op.add_column("purchase_items", sa.Column("receipt_url", sa.Text(), nullable=True))
    op.create_index("ix_purchase_items_serial_number", "purchase_items", ["serial_number"])
    op.create_index("ix_purchase_items_psa_cert_no", "purchase_items", ["psa_cert_no"])
    op.create_index("ix_purchase_items_barcode", "purchase_items", ["barcode"])

    # --- inventory_statuses master ---
    op.create_table(
        "inventory_statuses",
        sa.Column("status_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("code", name="uq_inventory_statuses_code"),
    )

    # --- inventory_lots: status (VARCHAR) -> status_id (FK) ---
    op.drop_column("inventory_lots", "status")
    op.add_column(
        "inventory_lots",
        sa.Column(
            "status_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("inventory_statuses.status_id"),
            nullable=False,
        ),
    )
    op.create_index("ix_inventory_lots_status_id", "inventory_lots", ["status_id"])


def downgrade() -> None:
    op.drop_index("ix_inventory_lots_status_id", table_name="inventory_lots")
    op.drop_column("inventory_lots", "status_id")
    op.add_column(
        "inventory_lots",
        sa.Column("status", sa.String(20), nullable=False, server_default="IN_STOCK"),
    )

    op.drop_table("inventory_statuses")

    op.drop_index("ix_purchase_items_barcode", table_name="purchase_items")
    op.drop_index("ix_purchase_items_psa_cert_no", table_name="purchase_items")
    op.drop_index("ix_purchase_items_serial_number", table_name="purchase_items")
    for col in (
        "receipt_url",
        "invoice_no",
        "purchase_method",
        "seller_id",
        "seller_name",
        "purchase_source",
        "barcode",
        "psa_cert_no",
        "serial_number",
    ):
        op.drop_column("purchase_items", col)

    for table in ("price_snapshots", "sales", "inventory_lots", "purchase_items"):
        op.drop_index(f"ix_{table}_organization_id", table_name=table)
        op.drop_column(table, "organization_id")

    op.drop_index("ix_purchases_user_id", table_name="purchases")
    op.drop_column("purchases", "user_id")
