import uuid

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class RecommendationResultLog(Base, CreatedAtMixin):
    """API層（POST /api/v1/analysis）がRecommendation Engineの結果を保存するスナップショット。

    GET /api/v1/recommendations はこのテーブルから直近の結果を返す。判定・計算は
    一切行わず、Recommendation Engineがすでに算出した値をそのまま保存するだけ。

    analysis_id はPOST /api/v1/analysis経由の場合は必ず設定される。Job Layer
    （recommendation_refresh_job）のように単発のAnalysis Orchestrator実行を伴わない
    バッチ更新の場合はNULLになりうる。
    """

    __tablename__ = "recommendation_results"

    recommendation_result_id: Mapped[uuid.UUID] = uuid_pk("recommendation_result_id")
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("analysis_runs.analysis_id"), nullable=True, index=True
    )
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    reasons: Mapped[list] = mapped_column(JSONB, nullable=False)

    analysis_run: Mapped["AnalysisRun"] = relationship(back_populates="recommendation_results")
