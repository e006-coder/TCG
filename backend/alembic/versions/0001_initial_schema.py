"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-08-05

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- game_titles ---
    op.create_table(
        "game_titles",
        sa.Column("game_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("code", sa.String(20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("name", name="uq_game_titles_name"),
        sa.UniqueConstraint("code", name="uq_game_titles_code"),
    )

    # --- series ---
    op.create_table(
        "series",
        sa.Column("series_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "game_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("game_titles.game_id"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("series_code", sa.String(50), nullable=True),
        sa.Column("release_date", sa.Date(), nullable=True),
        sa.Column("is_discontinued", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_series_game_id", "series", ["game_id"])
    op.create_index("ix_series_series_code", "series", ["series_code"])

    # --- cards ---
    op.create_table(
        "cards",
        sa.Column("card_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "series_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("series.series_id"),
            nullable=False,
        ),
        sa.Column("card_number", sa.String(50), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("rarity", sa.String(50), nullable=True),
        sa.Column("language", sa.String(20), nullable=False, server_default="ja"),
        sa.Column("release_date", sa.Date(), nullable=True),
        sa.Column("is_promo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_alt_art", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("series_id", "card_number", name="uq_cards_series_id_card_number"),
    )
    op.create_index("ix_cards_series_id", "cards", ["series_id"])
    op.create_index("ix_cards_name", "cards", ["name"])

    # --- card_aliases ---
    op.create_table(
        "card_aliases",
        sa.Column("alias_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("alias_text", sa.String(255), nullable=False),
        sa.Column("alias_type", sa.String(50), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_card_aliases_card_id", "card_aliases", ["card_id"])
    op.create_index("ix_card_aliases_alias_text", "card_aliases", ["alias_text"])

    # --- card_images ---
    op.create_table(
        "card_images",
        sa.Column("image_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("provider", sa.String(50), nullable=True),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("hash", sa.String(255), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_card_images_card_id", "card_images", ["card_id"])

    # --- marketplaces ---
    op.create_table(
        "marketplaces",
        sa.Column("marketplace_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=True),
        sa.Column("code", sa.String(50), nullable=True),
        sa.Column("fee_rate", sa.Numeric(5, 2), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    # --- market_prices ---
    op.create_table(
        "market_prices",
        sa.Column("price_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column(
            "marketplace_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("marketplaces.marketplace_id"),
            nullable=False,
        ),
        sa.Column("price", sa.Integer(), nullable=True),
        sa.Column("listing_price", sa.Integer(), nullable=True),
        sa.Column("sold_price", sa.Integer(), nullable=True),
        sa.Column("listing_count", sa.Integer(), nullable=True),
        sa.Column("sold_count", sa.Integer(), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_market_prices_marketplace_id", "market_prices", ["marketplace_id"])
    op.create_index(
        "ix_market_prices_card_id_captured_at",
        "market_prices",
        ["card_id", sa.text("captured_at DESC")],
    )

    # --- judge_histories ---
    op.create_table(
        "judge_histories",
        sa.Column("judge_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "card_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("cards.card_id"), nullable=False
        ),
        sa.Column("input_json", postgresql.JSONB(), nullable=True),
        sa.Column("score_json", postgresql.JSONB(), nullable=True),
        sa.Column("output_json", postgresql.JSONB(), nullable=True),
        sa.Column("total_score", sa.Integer(), nullable=True),
        sa.Column("result", sa.String(20), nullable=True),
        sa.Column("confidence", sa.Numeric(5, 2), nullable=True),
        sa.Column("model_version", sa.String(50), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index(
        "ix_judge_histories_card_id_created_at",
        "judge_histories",
        ["card_id", sa.text("created_at DESC")],
    )

    # --- judge_snapshots ---
    op.create_table(
        "judge_snapshots",
        sa.Column("snapshot_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "judge_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("judge_histories.judge_id"),
            nullable=False,
        ),
        sa.Column("market_data", postgresql.JSONB(), nullable=True),
        sa.Column("rule_setting", postgresql.JSONB(), nullable=True),
        sa.Column("fee_setting", postgresql.JSONB(), nullable=True),
        sa.Column("chart_data", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_judge_snapshots_judge_id", "judge_snapshots", ["judge_id"])


def downgrade() -> None:
    op.drop_table("judge_snapshots")
    op.drop_table("judge_histories")
    op.drop_table("market_prices")
    op.drop_table("marketplaces")
    op.drop_table("card_images")
    op.drop_table("card_aliases")
    op.drop_table("cards")
    op.drop_table("series")
    op.drop_table("game_titles")
