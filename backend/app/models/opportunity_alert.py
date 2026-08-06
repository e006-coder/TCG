import uuid

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class OpportunityAlert(Base, CreatedAtMixin):
    """API層（POST /api/v1/analysis）がOpportunity Engineの検知結果を保存するスナップショット。

    GET /api/v1/opportunities はこのテーブルから直近の結果を返す。判定・計算は
    一切行わず、Opportunity Engineがすでに検知した値をそのまま保存するだけ。

    analysis_id はPOST /api/v1/analysis経由の場合は必ず設定される。Job Layer
    （opportunity_scan_job）のように単発のAnalysis Orchestrator実行を伴わない
    定期スキャンの場合はNULLになりうる。
    """

    __tablename__ = "opportunity_alerts"

    opportunity_alert_id: Mapped[uuid.UUID] = uuid_pk("opportunity_alert_id")
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("analysis_runs.analysis_id"), nullable=True, index=True
    )
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
    opportunity_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    reasons: Mapped[list] = mapped_column(JSONB, nullable=False)

    analysis_run: Mapped["AnalysisRun"] = relationship(back_populates="opportunity_alerts")
