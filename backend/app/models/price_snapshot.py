import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class PriceSnapshot(Base, CreatedAtMixin):
    """AI判定時点の市場価格を完全保存する。将来のAI学習・判定再現・監査に利用する。"""

    __tablename__ = "price_snapshots"

    snapshot_id: Mapped[uuid.UUID] = uuid_pk("snapshot_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    judge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("judge_histories.judge_id"), nullable=False, index=True
    )
    marketplace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("marketplaces.marketplace_id"), nullable=False, index=True
    )
    sold_price: Mapped[int | None] = mapped_column(Integer)
    listing_price: Mapped[int | None] = mapped_column(Integer)
    listing_count: Mapped[int | None] = mapped_column(Integer)
    market_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    confidence: Mapped[float | None] = mapped_column(Numeric(5, 2))
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    judge_history: Mapped["JudgeHistory"] = relationship(back_populates="price_snapshots")
    marketplace: Mapped["Marketplace"] = relationship(back_populates="price_snapshots")
