import uuid

from sqlalchemy import Computed, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk

_SEARCH_VECTOR_EXPR = "to_tsvector('simple', coalesce(alias_text, ''))"


class CardAlias(Base, CreatedAtMixin):
    """検索補助用の別名。alias_type で 略称(abbreviation) / 英語名(en) / ひらがな(hiragana) / カタカナ(katakana) 等を区別する。"""

    __tablename__ = "card_aliases"
    __table_args__ = (
        Index(
            "ix_card_aliases_alias_text_trgm",
            "alias_text",
            postgresql_using="gin",
            postgresql_ops={"alias_text": "gin_trgm_ops"},
        ),
        Index("ix_card_aliases_search_vector", "search_vector", postgresql_using="gin"),
    )

    alias_id: Mapped[uuid.UUID] = uuid_pk("alias_id")
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
    alias_text: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    alias_type: Mapped[str | None] = mapped_column(String(50))
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR, Computed(_SEARCH_VECTOR_EXPR, persisted=True)
    )

    card: Mapped["Card"] = relationship(back_populates="aliases")
