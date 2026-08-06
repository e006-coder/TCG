"""search: pg_trgm + Full Text Search (tsvector) + GIN indexes for card search

Covers: カード名(cards.name) / 型番(cards.card_number) / シリーズ(series.name) /
略称・英語名・ひらがな・カタカナ(card_aliases.alias_text, distinguished by alias_type).

Revision ID: 0005_search_pg_trgm_fts
Revises: 0004_card_update_pendings
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005_search_pg_trgm_fts"
down_revision: str | None = "0004_card_update_pendings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # --- cards ---
    op.add_column(
        "cards",
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed(
                "to_tsvector('simple', coalesce(name, '') || ' ' || coalesce(card_number, ''))",
                persisted=True,
            ),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_cards_name_trgm",
        "cards",
        ["name"],
        postgresql_using="gin",
        postgresql_ops={"name": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_cards_card_number_trgm",
        "cards",
        ["card_number"],
        postgresql_using="gin",
        postgresql_ops={"card_number": "gin_trgm_ops"},
    )
    op.create_index("ix_cards_search_vector", "cards", ["search_vector"], postgresql_using="gin")

    # --- series ---
    op.add_column(
        "series",
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('simple', coalesce(name, ''))", persisted=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_series_name_trgm",
        "series",
        ["name"],
        postgresql_using="gin",
        postgresql_ops={"name": "gin_trgm_ops"},
    )
    op.create_index("ix_series_search_vector", "series", ["search_vector"], postgresql_using="gin")

    # --- card_aliases ---
    op.add_column(
        "card_aliases",
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('simple', coalesce(alias_text, ''))", persisted=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_card_aliases_alias_text_trgm",
        "card_aliases",
        ["alias_text"],
        postgresql_using="gin",
        postgresql_ops={"alias_text": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_card_aliases_search_vector", "card_aliases", ["search_vector"], postgresql_using="gin"
    )


def downgrade() -> None:
    op.drop_index("ix_card_aliases_search_vector", table_name="card_aliases")
    op.drop_index("ix_card_aliases_alias_text_trgm", table_name="card_aliases")
    op.drop_column("card_aliases", "search_vector")

    op.drop_index("ix_series_search_vector", table_name="series")
    op.drop_index("ix_series_name_trgm", table_name="series")
    op.drop_column("series", "search_vector")

    op.drop_index("ix_cards_search_vector", table_name="cards")
    op.drop_index("ix_cards_card_number_trgm", table_name="cards")
    op.drop_index("ix_cards_name_trgm", table_name="cards")
    op.drop_column("cards", "search_vector")

    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
