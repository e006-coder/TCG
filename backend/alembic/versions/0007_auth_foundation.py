"""auth foundation: organizations, users, watchlists, favorites, search_logs,
inventory/purchase_history/sales_history/settings stubs, and org/user scoping
of judge_histories.

Revision ID: 0007_auth_foundation
Revises: 0006_card_external_mappings
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0007_auth_foundation"
down_revision: str | None = "0006_card_external_mappings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- organizations ---
    op.create_table(
        "organizations",
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    # --- users ---
    op.create_table(
        "users",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(255), nullable=True),
        sa.Column("display_name", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_users_organization_id", "users", ["organization_id"])
    op.create_index("ix_users_email", "users", ["email"])

    # --- watchlists ---
    op.create_table(
        "watchlists",
        sa.Column("watchlist_id", postgresql.UUID(as_uuid=True), primary_key=True),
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
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("user_id", "card_id", name="uq_watchlists_user_id_card_id"),
    )
    op.create_index("ix_watchlists_organization_id", "watchlists", ["organization_id"])
    op.create_index("ix_watchlists_user_id", "watchlists", ["user_id"])
    op.create_index("ix_watchlists_card_id", "watchlists", ["card_id"])

    # --- favorites ---
    op.create_table(
        "favorites",
        sa.Column("favorite_id", postgresql.UUID(as_uuid=True), primary_key=True),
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
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("user_id", "card_id", name="uq_favorites_user_id_card_id"),
    )
    op.create_index("ix_favorites_organization_id", "favorites", ["organization_id"])
    op.create_index("ix_favorites_user_id", "favorites", ["user_id"])
    op.create_index("ix_favorites_card_id", "favorites", ["card_id"])

    # --- search_logs ---
    op.create_table(
        "search_logs",
        sa.Column("search_log_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False
        ),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("resolved_status", sa.String(20), nullable=False),
        sa.Column(
            "resolved_card_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cards.card_id"),
            nullable=True,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_search_logs_organization_id", "search_logs", ["organization_id"])
    op.create_index("ix_search_logs_user_id", "search_logs", ["user_id"])

    # --- inventory / purchase_history / sales_history / settings: minimal stubs ---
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
    op.create_index("ix_inventory_organization_id", "inventory", ["organization_id"])
    op.create_index("ix_inventory_user_id", "inventory", ["user_id"])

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
    op.create_index("ix_purchase_history_organization_id", "purchase_history", ["organization_id"])
    op.create_index("ix_purchase_history_user_id", "purchase_history", ["user_id"])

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
    op.create_index("ix_sales_history_organization_id", "sales_history", ["organization_id"])
    op.create_index("ix_sales_history_user_id", "sales_history", ["user_id"])

    op.create_table(
        "settings",
        sa.Column("setting_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False
        ),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("user_id", "key", name="uq_settings_user_id_key"),
    )
    op.create_index("ix_settings_organization_id", "settings", ["organization_id"])
    op.create_index("ix_settings_user_id", "settings", ["user_id"])

    # --- judge_histories: add organization_id / user_id (table currently empty) ---
    op.add_column(
        "judge_histories",
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.organization_id"),
            nullable=False,
        ),
    )
    op.add_column(
        "judge_histories",
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False
        ),
    )
    op.create_index("ix_judge_histories_organization_id", "judge_histories", ["organization_id"])
    op.create_index("ix_judge_histories_user_id", "judge_histories", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_judge_histories_user_id", table_name="judge_histories")
    op.drop_index("ix_judge_histories_organization_id", table_name="judge_histories")
    op.drop_column("judge_histories", "user_id")
    op.drop_column("judge_histories", "organization_id")

    op.drop_table("settings")
    op.drop_table("sales_history")
    op.drop_table("purchase_history")
    op.drop_table("inventory")
    op.drop_table("search_logs")
    op.drop_table("favorites")
    op.drop_table("watchlists")
    op.drop_table("users")
    op.drop_table("organizations")
