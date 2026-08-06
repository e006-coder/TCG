"""Opportunity Engine: 市場データから仕入機会・異常状態を検知し通知対象を生成する。

市場機会検知のみを担当する。価格計算（Price Engine相当の計算）・利益計算・
Rule判定・Decisionの変更・BUY判断は一切行わない。
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.services.opportunity import detector, repository
from app.services.opportunity.constants import (
    LOW_CONFIDENCE_SEVERITY_DOWNGRADE_THRESHOLD,
    OPPORTUNITY_MARKET_GAP,
    OPPORTUNITY_PRICE_DROP,
    OPPORTUNITY_PRICE_SPIKE,
    OPPORTUNITY_SUPPLY_DROP,
    SEVERITY_HIGH_THRESHOLD,
    SEVERITY_MEDIUM_THRESHOLD,
)
from app.services.opportunity.exceptions import MissingThresholdConfigurationError
from app.services.opportunity.schemas import (
    OpportunityInput,
    OpportunityResult,
    OpportunitySeverity,
)

_DETECTORS = (
    (OPPORTUNITY_PRICE_DROP, detector.detect_price_drop),
    (OPPORTUNITY_PRICE_SPIKE, detector.detect_price_spike),
    (OPPORTUNITY_MARKET_GAP, detector.detect_market_gap),
    (OPPORTUNITY_SUPPLY_DROP, detector.detect_supply_drop),
)

_DOWNGRADE = {
    OpportunitySeverity.HIGH: OpportunitySeverity.MEDIUM,
    OpportunitySeverity.MEDIUM: OpportunitySeverity.LOW,
    OpportunitySeverity.LOW: OpportunitySeverity.LOW,
}


def _score_to_severity(score: Decimal) -> OpportunitySeverity:
    if score >= SEVERITY_HIGH_THRESHOLD:
        return OpportunitySeverity.HIGH
    if score >= SEVERITY_MEDIUM_THRESHOLD:
        return OpportunitySeverity.MEDIUM
    return OpportunitySeverity.LOW


def detect_opportunities(
    data: OpportunityInput, thresholds: dict[str, Decimal]
) -> list[OpportunityResult]:
    """DB非依存の検知ロジック本体。閾値(thresholds)は呼び出し側が用意する。

    同一カードで複数の検知タイプが同時に該当する場合は、それぞれをOpportunityResultとして返す。
    """
    results: list[OpportunityResult] = []

    for opportunity_type, detect_fn in _DETECTORS:
        if opportunity_type not in thresholds:
            raise MissingThresholdConfigurationError(opportunity_type)

        triggered, score, reasons = detect_fn(data.market_price, thresholds[opportunity_type])
        if not triggered:
            continue

        severity = _score_to_severity(score)
        if (
            data.confidence_result is not None
            and data.confidence_result.confidence_score
            < LOW_CONFIDENCE_SEVERITY_DOWNGRADE_THRESHOLD
        ):
            severity = _DOWNGRADE[severity]
            reasons = reasons + [
                f"データ信頼度が低いため深刻度を1段階引き下げ（confidence_score={data.confidence_result.confidence_score}点）"
            ]

        if data.recommendation_result is not None:
            reasons = reasons + [
                f"Recommendation優先度: {data.recommendation_result.priority.value}"
                f"（decision={data.recommendation_result.decision.value}）"
            ]

        results.append(
            OpportunityResult(
                card_id=data.card_id,
                opportunity_type=opportunity_type,
                severity=severity,
                score=score,
                reasons=reasons,
            )
        )

    return results


def detect(db: Session, data: OpportunityInput) -> list[OpportunityResult]:
    """opportunity_rulesテーブルから閾値を取得し、detect_opportunities()を実行する。"""
    thresholds = {r.opportunity_type: Decimal(r.threshold) for r in repository.get_active_rules(db)}
    return detect_opportunities(data, thresholds)
