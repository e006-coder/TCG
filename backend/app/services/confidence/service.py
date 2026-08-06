"""Confidence Engine: 市場データ・価格情報・取引情報の信頼度を算出する。

データの信用度評価のみを担当する。価格計算・利益計算・Rule判定・BUY/PASS判断・
AIモデル利用は一切行わない。
"""

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.services.confidence import repository, scorer
from app.services.confidence.constants import (
    GRADE_HIGH_THRESHOLD,
    GRADE_MEDIUM_THRESHOLD,
    METRIC_DATA_FRESHNESS,
    METRIC_DATA_VOLUME,
    METRIC_MARKET_CONSENSUS,
    METRIC_MARKET_SOURCE,
)
from app.services.confidence.exceptions import MissingWeightConfigurationError
from app.services.confidence.schemas import (
    ConfidenceEvaluationInput,
    ConfidenceFactor,
    ConfidenceGrade,
    ConfidenceResult,
)


def _round_score(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _score_to_grade(score: Decimal) -> ConfidenceGrade:
    if score >= GRADE_HIGH_THRESHOLD:
        return ConfidenceGrade.HIGH
    if score >= GRADE_MEDIUM_THRESHOLD:
        return ConfidenceGrade.MEDIUM
    return ConfidenceGrade.LOW


def evaluate(
    data: ConfidenceEvaluationInput,
    weights: dict[str, Decimal],
    now: datetime | None = None,
) -> ConfidenceResult:
    """DB非依存の判定ロジック本体。配点(weights)は呼び出し側が用意する。"""
    reference_time = now or datetime.now(timezone.utc)

    raw_scores = {
        METRIC_MARKET_SOURCE: scorer.score_market_source(data.source_priority),
        METRIC_DATA_FRESHNESS: scorer.score_data_freshness(data.captured_at, reference_time),
        METRIC_DATA_VOLUME: scorer.score_data_volume(data.data_count),
        METRIC_MARKET_CONSENSUS: scorer.score_market_consensus(data.market_price_points),
    }

    breakdown: list[ConfidenceFactor] = []
    factors: list[str] = []
    total = Decimal("0")

    for metric_name, raw_score in raw_scores.items():
        if metric_name not in weights:
            raise MissingWeightConfigurationError(metric_name)
        max_points = weights[metric_name]
        points = scorer.apply_weight(raw_score, max_points)
        breakdown.append(
            ConfidenceFactor(
                factor_name=metric_name, raw_score=raw_score, points=points, max_points=max_points
            )
        )
        factors.append(f"{metric_name}: {raw_score}/100点 → {points}/{max_points}点")
        total += points

    total = _round_score(total)

    return ConfidenceResult(
        confidence_score=total,
        grade=_score_to_grade(total),
        factors=factors,
        breakdown=breakdown,
    )


def calculate_confidence(db: Session, data: ConfidenceEvaluationInput) -> ConfidenceResult:
    """confidence_weightsテーブルから配点を取得し、evaluate()を実行する。"""
    weights = {w.metric_name: Decimal(w.max_points) for w in repository.get_active_weights(db)}
    return evaluate(data, weights)
