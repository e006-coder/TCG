import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class AnalysisRun(Base, CreatedAtMixin):
    """Card分析結果を監査可能な形で保存する履歴。

    Application Layer（analyze()）が返した確定済みの結果（decision/score/
    confidence_score）を保存するだけで、新たな判断・計算は一切行わない。
    API Layer（app/api/repository.py）からのみ書き込む。
    """

    __tablename__ = "analysis_runs"

    analysis_id: Mapped[uuid.UUID] = uuid_pk("analysis_id")
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)

    recommendation_results: Mapped[list["RecommendationResultLog"]] = relationship(
        back_populates="analysis_run"
    )
    opportunity_alerts: Mapped[list["OpportunityAlert"]] = relationship(
        back_populates="analysis_run"
    )
