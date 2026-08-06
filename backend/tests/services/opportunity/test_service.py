from decimal import Decimal
from uuid import uuid4

import pytest

from app.services.confidence.schemas import ConfidenceGrade, ConfidenceResult
from app.services.opportunity.constants import DEFAULT_RULES, OPPORTUNITY_PRICE_DROP
from app.services.opportunity.exceptions import MissingThresholdConfigurationError
from app.services.opportunity.schemas import MarketPriceInput, OpportunityInput, OpportunitySeverity
from app.services.opportunity.service import detect_opportunities


def _thresholds() -> dict[str, Decimal]:
    return {row["opportunity_type"]: row["threshold"] for row in DEFAULT_RULES}


def test_price_drop_scenario_is_detected():
    """現在価格80000円・30日平均100000円 -> PRICE_DROP検知。"""
    data = OpportunityInput(
        card_id=uuid4(),
        market_price=MarketPriceInput(
            current_price=Decimal("80000"), average_30d_price=Decimal("100000")
        ),
    )

    results = detect_opportunities(data, _thresholds())

    assert any(r.opportunity_type == OPPORTUNITY_PRICE_DROP for r in results)


def test_no_opportunity_detected_when_data_is_unremarkable():
    data = OpportunityInput(
        card_id=uuid4(),
        market_price=MarketPriceInput(
            current_price=Decimal("100000"), average_30d_price=Decimal("100000")
        ),
    )

    results = detect_opportunities(data, _thresholds())

    assert results == []


def test_multiple_opportunities_detected_simultaneously():
    data = OpportunityInput(
        card_id=uuid4(),
        market_price=MarketPriceInput(
            current_price=Decimal("80000"),
            average_30d_price=Decimal("100000"),  # PRICE_DROP
            listing_count_current=5,
            listing_count_previous=10,  # SUPPLY_DROP
        ),
    )

    results = detect_opportunities(data, _thresholds())

    detected_types = {r.opportunity_type for r in results}
    assert detected_types == {"PRICE_DROP", "SUPPLY_DROP"}


def test_low_confidence_downgrades_severity():
    data_high_conf = OpportunityInput(
        card_id=uuid4(),
        market_price=MarketPriceInput(
            current_price=Decimal("50000"), average_30d_price=Decimal("100000")
        ),
        confidence_result=ConfidenceResult(
            confidence_score=Decimal("90"), grade=ConfidenceGrade.HIGH, factors=[], breakdown=[]
        ),
    )
    data_low_conf = OpportunityInput(
        card_id=uuid4(),
        market_price=MarketPriceInput(
            current_price=Decimal("50000"), average_30d_price=Decimal("100000")
        ),
        confidence_result=ConfidenceResult(
            confidence_score=Decimal("30"), grade=ConfidenceGrade.LOW, factors=[], breakdown=[]
        ),
    )

    high_conf_result = next(
        r
        for r in detect_opportunities(data_high_conf, _thresholds())
        if r.opportunity_type == "PRICE_DROP"
    )
    low_conf_result = next(
        r
        for r in detect_opportunities(data_low_conf, _thresholds())
        if r.opportunity_type == "PRICE_DROP"
    )

    assert high_conf_result.severity == OpportunitySeverity.HIGH  # score=50 -> HIGH
    assert low_conf_result.severity == OpportunitySeverity.MEDIUM  # HIGHから1段階引き下げ
    assert any("信頼度" in r for r in low_conf_result.reasons)


def test_missing_threshold_raises():
    data = OpportunityInput(
        card_id=uuid4(),
        market_price=MarketPriceInput(
            current_price=Decimal("80000"), average_30d_price=Decimal("100000")
        ),
    )
    incomplete_thresholds = {"PRICE_DROP": Decimal("80")}  # 他3種の閾値が欠けている

    with pytest.raises(MissingThresholdConfigurationError):
        detect_opportunities(data, incomplete_thresholds)
