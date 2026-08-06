from decimal import Decimal

import pytest

from app.services.pricing import calculator
from app.services.pricing.exceptions import InvalidPriceInputError


def test_calculate_total_investment():
    total = calculator.calculate_total_investment(
        purchase_price=Decimal("10000"),
        purchase_fee=Decimal("500"),
        shipping_cost=Decimal("200"),
        grading_fee=Decimal("1000"),
    )
    assert total == Decimal("11700")


def test_calculate_sell_fee_amount():
    fee = calculator.calculate_sell_fee_amount(
        sell_price=Decimal("20000"), sell_fee_rate=Decimal("0.10")
    )
    assert fee == Decimal("2000")


def test_calculate_profit_amount():
    profit = calculator.calculate_profit_amount(
        sell_price=Decimal("20000"),
        sell_fee_amount=Decimal("2000"),
        total_investment=Decimal("11700"),
    )
    assert profit == Decimal("6300")


def test_calculate_profit_margin_percent_uses_sell_price_as_denominator():
    """利益率(Margin) = 利益額 ÷ 販売価格 × 100"""
    margin = calculator.calculate_profit_margin_percent(
        profit_amount=Decimal("6300"), sell_price=Decimal("20000")
    )
    assert margin == Decimal("31.5")


def test_calculate_roi_percent_uses_total_investment_as_denominator():
    """ROI = 利益額 ÷ 総投資額 × 100"""
    roi = calculator.calculate_roi_percent(
        profit_amount=Decimal("6300"), total_investment=Decimal("11700")
    )
    assert roi == Decimal("53.8")


def test_margin_and_roi_are_distinct_metrics():
    margin = calculator.calculate_profit_margin_percent(
        profit_amount=Decimal("6300"), sell_price=Decimal("20000")
    )
    roi = calculator.calculate_roi_percent(
        profit_amount=Decimal("6300"), total_investment=Decimal("11700")
    )
    assert margin != roi


def test_profit_margin_percent_raises_when_sell_price_is_zero():
    with pytest.raises(InvalidPriceInputError):
        calculator.calculate_profit_margin_percent(
            profit_amount=Decimal("100"), sell_price=Decimal("0")
        )


def test_roi_percent_raises_when_total_investment_is_negative():
    with pytest.raises(InvalidPriceInputError):
        calculator.calculate_roi_percent(
            profit_amount=Decimal("100"), total_investment=Decimal("-500")
        )


def test_calculate_profit_amount_can_be_negative_on_a_loss():
    profit = calculator.calculate_profit_amount(
        sell_price=Decimal("5000"),
        sell_fee_amount=Decimal("500"),
        total_investment=Decimal("11700"),
    )
    assert profit == Decimal("-7200")

    margin = calculator.calculate_profit_margin_percent(profit, sell_price=Decimal("5000"))
    assert margin == Decimal("-144.0")

    roi = calculator.calculate_roi_percent(profit, total_investment=Decimal("11700"))
    assert roi == Decimal("-61.5")
