from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.services.confidence.constants import DEFAULT_WEIGHTS
from app.services.confidence.exceptions import MissingWeightConfigurationError
from app.services.confidence.schemas import ConfidenceEvaluationInput, ConfidenceGrade
from app.services.confidence.service import evaluate


def _weights() -> dict[str, Decimal]:
    return {row["metric_name"]: row["max_points"] for row in DEFAULT_WEIGHTS}


def test_evaluate_high_confidence_scenario():
    """SNKRDUNK成約(source_priority=1)・24時間以内・100件以上のケース -> confidence_score90以上。"""
    now = datetime(2026, 8, 6, 12, 0, 0, tzinfo=timezone.utc)
    data = ConfidenceEvaluationInput(
        source_priority=1,
        captured_at=now - timedelta(hours=1),
        data_count=120,
        market_price_points=[],  # 市場一致度は仮実装のため未指定（中立値が使われる）
    )

    result = evaluate(data, _weights(), now=now)

    assert result.confidence_score >= Decimal("90")
    assert result.grade == ConfidenceGrade.HIGH
    assert len(result.factors) == 4
    assert len(result.breakdown) == 4


def test_evaluate_low_confidence_scenario():
    now = datetime(2026, 8, 6, 12, 0, 0, tzinfo=timezone.utc)
    data = ConfidenceEvaluationInput(
        source_priority=4,
        captured_at=now - timedelta(days=90),
        data_count=0,
        market_price_points=[Decimal("1000"), Decimal("3000")],
    )

    result = evaluate(data, _weights(), now=now)

    assert result.confidence_score < Decimal("50")
    assert result.grade == ConfidenceGrade.LOW


def test_evaluate_raises_when_weight_missing():
    now = datetime(2026, 8, 6, 12, 0, 0, tzinfo=timezone.utc)
    data = ConfidenceEvaluationInput(source_priority=1, captured_at=now, data_count=100)

    incomplete_weights = {"MARKET_SOURCE": Decimal("30")}  # 他3指標の配点が欠けている

    with pytest.raises(MissingWeightConfigurationError):
        evaluate(data, incomplete_weights, now=now)


def test_score_breakdown_sums_to_confidence_score():
    now = datetime(2026, 8, 6, 12, 0, 0, tzinfo=timezone.utc)
    data = ConfidenceEvaluationInput(source_priority=1, captured_at=now, data_count=100)

    result = evaluate(data, _weights(), now=now)

    breakdown_sum = sum((item.points for item in result.breakdown), Decimal("0"))
    assert result.confidence_score == breakdown_sum.quantize(Decimal("1"))
