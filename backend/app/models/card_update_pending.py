import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class CardUpdatePending(Base, TimestampMixin):
    """CardMaster自動更新の保留テーブル。

    シリーズ不一致・カード番号不一致・カード名類似度90%未満のいずれかに該当し、
    既存cardsを自動更新できなかった候補データを保存する。人による確認・反映を待つ。
    """

    __tablename__ = "card_update_pendings"

    pending_id: Mapped[uuid.UUID] = uuid_pk("pending_id")
    candidate_card_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), index=True
    )
    series_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("series.series_id"), index=True
    )

    card_number: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    rarity: Mapped[str | None] = mapped_column(String(50))
    language: Mapped[str] = mapped_column(String(20), default="ja", nullable=False)
    release_date: Mapped[date | None] = mapped_column(Date)
    is_promo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_alt_art: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    source_provider: Mapped[str | None] = mapped_column(String(50))
    reasons: Mapped[list] = mapped_column(JSONB, nullable=False)
    name_similarity: Mapped[float | None] = mapped_column(Numeric(5, 2))
    raw_payload: Mapped[dict | None] = mapped_column(JSONB)

    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    candidate_card: Mapped["Card"] = relationship(back_populates="update_pendings")
