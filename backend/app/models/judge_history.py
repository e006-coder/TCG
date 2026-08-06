import uuid

from sqlalchemy import ForeignKey, Index, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class JudgeHistory(Base, CreatedAtMixin):
    """AI判定履歴。計算・判定結果はプログラムロジックで算出したものを保存する。"""

    __tablename__ = "judge_histories"
    __table_args__ = (
        Index(
            "ix_judge_histories_card_id_created_at",
            "card_id",
            text("created_at DESC"),
        ),
    )

    judge_id: Mapped[uuid.UUID] = uuid_pk("judge_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False
    )

    input_json: Mapped[dict | None] = mapped_column(JSONB)
    score_json: Mapped[dict | None] = mapped_column(JSONB)
    output_json: Mapped[dict | None] = mapped_column(JSONB)

    total_score: Mapped[int | None] = mapped_column(Integer)
    result: Mapped[str | None] = mapped_column(String(20))
    confidence: Mapped[float | None] = mapped_column(Numeric(5, 2))

    model_version: Mapped[str | None] = mapped_column(String(50))

    card: Mapped["Card"] = relationship(back_populates="judge_histories")
    snapshots: Mapped[list["JudgeSnapshot"]] = relationship(back_populates="judge_history")
    price_snapshots: Mapped[list["PriceSnapshot"]] = relationship(back_populates="judge_history")
