from decimal import Decimal

from app.services.opportunity import detector
from app.services.opportunity.schemas import MarketPriceInput


def test_detect_price_drop_triggers_at_threshold():
    """現在価格80000円・30日平均100000円 -> PRICE_DROP検知（80% <= 閾値80%）。"""
    market_price = MarketPriceInput(
        current_price=Decimal("80000"), average_30d_price=Decimal("100000")
    )

    triggered, score, reasons = detector.detect_price_drop(market_price, Decimal("80"))

    assert triggered is True
    assert score == Decimal("20.00")
    assert len(reasons) == 1


def test_detect_price_drop_not_triggered_above_threshold():
    market_price = MarketPriceInput(
        current_price=Decimal("85000"), average_30d_price=Decimal("100000")
    )

    triggered, score, reasons = detector.detect_price_drop(market_price, Decimal("80"))

    assert triggered is False


def test_detect_price_drop_returns_false_when_average_missing():
    market_price = MarketPriceInput(current_price=Decimal("80000"))

    triggered, score, reasons = detector.detect_price_drop(market_price, Decimal("80"))

    assert triggered is False
    assert score == Decimal("0")
    assert reasons == []


def test_detect_price_spike_triggers():
    market_price = MarketPriceInput(current_price=Decimal("12000"), price_7d_ago=Decimal("10000"))

    triggered, score, reasons = detector.detect_price_spike(market_price, Decimal("20"))

    assert triggered is True
    assert score == Decimal("20.00")


def test_detect_market_gap_triggers():
    market_price = MarketPriceInput(
        current_price=Decimal("10000"),
        market_prices=[Decimal("9000"), Decimal("11000")],
    )

    triggered, score, reasons = detector.detect_market_gap(market_price, Decimal("15"))

    assert triggered is True
    assert score == Decimal("20.00")  # (11000-9000)/10000*100


def test_detect_market_gap_returns_false_with_single_price():
    market_price = MarketPriceInput(
        current_price=Decimal("10000"), market_prices=[Decimal("10000")]
    )

    triggered, score, reasons = detector.detect_market_gap(market_price, Decimal("15"))

    assert triggered is False


def test_detect_supply_drop_triggers():
    market_price = MarketPriceInput(
        current_price=Decimal("10000"), listing_count_current=6, listing_count_previous=10
    )

    triggered, score, reasons = detector.detect_supply_drop(market_price, Decimal("30"))

    assert triggered is True
    assert score == Decimal("40.00")


def test_detect_supply_drop_not_triggered_below_threshold():
    market_price = MarketPriceInput(
        current_price=Decimal("10000"), listing_count_current=9, listing_count_previous=10
    )

    triggered, score, reasons = detector.detect_supply_drop(market_price, Decimal("30"))

    assert triggered is False
