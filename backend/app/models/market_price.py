import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class MarketPrice(Base, CreatedAtMixin):
    """価格履歴（追記専用）。新しい価格取得時は必ずINSERTのみで、既存行のUPDATE/DELETEは行わない。

    DBトリガー(trg_market_prices_no_update / trg_market_prices_no_delete、
    migration 0003_market_prices_append_only)によりUPDATE/DELETEはDBレベルで
    拒否される。将来のチャート生成・AI分析のため全履歴を保持する。
    """

    __tablename__ = "market_prices"
    __table_args__ = (
        Index(
            "ix_market_prices_card_id_captured_at",
            "card_id",
            text("captured_at DESC"),
        ),
    )

    price_id: Mapped[uuid.UUID] = uuid_pk("price_id")
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False
    )
    marketplace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("marketplaces.marketplace_id"), nullable=False, index=True
    )

    price: Mapped[int | None] = mapped_column(Integer)
    listing_price: Mapped[int | None] = mapped_column(Integer)
    sold_price: Mapped[int | None] = mapped_column(Integer)
    listing_count: Mapped[int | None] = mapped_column(Integer)
    sold_count: Mapped[int | None] = mapped_column(Integer)

    # 取得元優先順位: 1=SNKRDUNK成約 / 2=SNKRDUNK出品 / 3=BIGWEB販売 / 4以降=将来追加マーケット
    # Market Engine (app/services/market/service.py) がINSERT時に決定的ロジックで設定する。
    source_priority: Mapped[int] = mapped_column(Integer, nullable=False)

    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    card: Mapped["Card"] = relationship(back_populates="market_prices")
    marketplace: Mapped["Marketplace"] = relationship(back_populates="market_prices")
