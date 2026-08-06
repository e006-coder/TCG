from decimal import Decimal

from app.services.pricing.schemas import ProfitCalculationInput
from app.services.pricing.service import calculate_profit


def test_calculate_profit_matches_specified_scenario():
    """仕入価格10000円・購入手数料500円・送料200円・鑑定費1000円・
    販売価格20000円・販売手数料10%のシナリオ。

    利益率(Margin)とROIは別指標:
      - 利益率 = 利益額 ÷ 販売価格 × 100
      - ROI    = 利益額 ÷ 総投資額 × 100

    期待値: 総投資額11700円 / 販売手数料2000円 / 利益6300円 /
    利益率31.5% / ROI53.8%
    """
    result = calculate_profit(
        ProfitCalculationInput(
            purchase_price=Decimal("10000"),
            purchase_fee=Decimal("500"),
            shipping_cost=Decimal("200"),
            grading_fee=Decimal("1000"),
            sell_price=Decimal("20000"),
            sell_fee_rate=Decimal("0.10"),
        )
    )

    assert result.total_investment == Decimal("11700")
    assert result.sell_fee_amount == Decimal("2000")
    assert result.profit_amount == Decimal("6300")
    assert result.profit_margin_percent == Decimal("31.5")
    assert result.roi_percent == Decimal("53.8")
    assert result.profit_margin_percent != result.roi_percent


def test_calculate_profit_with_no_optional_fees():
    result = calculate_profit(
        ProfitCalculationInput(purchase_price=Decimal("1000"), sell_price=Decimal("1500"))
    )
    assert result.total_investment == Decimal("1000")
    assert result.sell_fee_amount == Decimal("0")
    assert result.profit_amount == Decimal("500")
    assert result.profit_margin_percent == Decimal("33.3")  # 500 / 1500 * 100
    assert result.roi_percent == Decimal("50.0")  # 500 / 1000 * 100
