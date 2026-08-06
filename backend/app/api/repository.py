"""API層のDBアクセスはこのRepository経由のみで行う（判断ロジック・計算処理は書かない）。

POST /api/v1/analysis がAnalysis Orchestratorの結果を保存し、
GET /api/v1/recommendations と GET /api/v1/opportunities がその結果を読み取る。

analysis_runs はCard分析結果を監査可能な形で保存する履歴テーブル。保存用途のみで、
ここに判断ロジックは書かない（analyze()が確定した値をそのまま保存するだけ）。
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AnalysisRun, OpportunityAlert, RecommendationResultLog
from app.services.opportunity.schemas import OpportunityResult
from app.services.recommendation.schemas import RecommendationResult


def save_analysis_run(
    db: Session,
    *,
    card_id: UUID,
    executed_at: datetime,
    decision: str,
    score: Decimal,
    confidence_score: Decimal,
) -> AnalysisRun:
    row = AnalysisRun(
        card_id=card_id,
        executed_at=executed_at,
        decision=decision,
        score=score,
        confidence_score=confidence_score,
    )
    db.add(row)
    db.flush()
    return row


def get_analysis_run(db: Session, analysis_id: UUID) -> AnalysisRun | None:
    return db.get(AnalysisRun, analysis_id)


def save_recommendation_result(
    db: Session, analysis_id: UUID | None, result: RecommendationResult
) -> RecommendationResultLog:
    row = RecommendationResultLog(
        analysis_id=analysis_id,
        card_id=result.card_id,
        rank=result.rank,
        priority=result.priority.value,
        decision=result.decision.value,
        score=result.score,
        reasons=result.reasons,
    )
    db.add(row)
    db.flush()
    return row


def save_opportunity_results(
    db: Session, analysis_id: UUID | None, results: list[OpportunityResult]
) -> list[OpportunityAlert]:
    rows = []
    for result in results:
        row = OpportunityAlert(
            analysis_id=analysis_id,
            card_id=result.card_id,
            opportunity_type=result.opportunity_type,
            severity=result.severity.value,
            score=result.score,
            reasons=result.reasons,
        )
        db.add(row)
        rows.append(row)
    db.flush()
    return rows


def get_recent_recommendations(
    db: Session, card_id: UUID | None, limit: int
) -> list[RecommendationResultLog]:
    stmt = (
        select(RecommendationResultLog)
        .order_by(RecommendationResultLog.created_at.desc())
        .limit(limit)
    )
    if card_id is not None:
        stmt = stmt.where(RecommendationResultLog.card_id == card_id)
    return list(db.execute(stmt).scalars().all())


def get_recent_opportunities(
    db: Session, card_id: UUID | None, severity: str | None, limit: int
) -> list[OpportunityAlert]:
    stmt = select(OpportunityAlert).order_by(OpportunityAlert.created_at.desc()).limit(limit)
    if card_id is not None:
        stmt = stmt.where(OpportunityAlert.card_id == card_id)
    if severity is not None:
        stmt = stmt.where(OpportunityAlert.severity == severity)
    return list(db.execute(stmt).scalars().all())
