import uuid
from datetime import date

from sqlalchemy import Boolean, Computed, Date, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk

_SEARCH_VECTOR_EXPR = (
    "to_tsvector('simple', coalesce(name, '') || ' ' || coalesce(card_number, ''))"
)


class Card(Base, TimestampMixin):
    """カードマスター。価格情報はここに持たせず market_prices で管理する。"""

    __tablename__ = "cards"
    __table_args__ = (
        UniqueConstraint("series_id", "card_number", name="uq_cards_series_id_card_number"),
        Index("ix_cards_name", "name"),
        Index(
            "ix_cards_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
        Index(
            "ix_cards_card_number_trgm",
            "card_number",
            postgresql_using="gin",
            postgresql_ops={"card_number": "gin_trgm_ops"},
        ),
        Index("ix_cards_search_vector", "search_vector", postgresql_using="gin"),
    )

    card_id: Mapped[uuid.UUID] = uuid_pk("card_id")
    series_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("series.series_id"), nullable=False, index=True
    )
    card_number: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    rarity: Mapped[str | None] = mapped_column(String(50))
    language: Mapped[str] = mapped_column(String(20), default="ja", nullable=False)
    release_date: Mapped[date | None] = mapped_column(Date)
    is_promo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_alt_art: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(100), index=True)

    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR, Computed(_SEARCH_VECTOR_EXPR, persisted=True)
    )

    series: Mapped["Series"] = relationship(back_populates="cards")
    aliases: Mapped[list["CardAlias"]] = relationship(back_populates="card")
    images: Mapped[list["CardImage"]] = relationship(back_populates="card")
    market_prices: Mapped[list["MarketPrice"]] = relationship(back_populates="card")
    judge_histories: Mapped[list["JudgeHistory"]] = relationship(back_populates="card")
    update_pendings: Mapped[list["CardUpdatePending"]] = relationship(
        back_populates="candidate_card"
    )
    external_mappings: Mapped[list["CardExternalMapping"]] = relationship(back_populates="card")
    purchase_items: Mapped[list["PurchaseItem"]] = relationship(back_populates="card")
    inventory_lots: Mapped[list["InventoryLot"]] = relationship(back_populates="card")
