"""利益計算の純粋関数群。DBアクセス・市場データ取得・AI判断は一切行わない。

全てDecimal型で計算し、float丸め誤差による金額のズレを防止する。
"""

from decimal import ROUND_HALF_UP, Decimal

from app.services.pricing.constants import PERCENT_MULTIPLIER, PERCENT_QUANTIZE, ZERO
from app.services.pricing.exceptions import InvalidPriceInputError


def calculate_total_investment(
    purchase_price: Decimal,
    purchase_fee: Decimal,
    shipping_cost: Decimal,
    grading_fee: Decimal,
) -> Decimal:
    """総投資額 = 仕入価格 + 購入手数料 + 送料 + 鑑定費"""
    return purchase_price + purchase_fee + shipping_cost + grading_fee


def calculate_sell_fee_amount(sell_price: Decimal, sell_fee_rate: Decimal) -> Decimal:
    """販売手数料額 = 販売価格 × 販売手数料率"""
    return sell_price * sell_fee_rate


def calculate_profit_amount(
    sell_price: Decimal,
    sell_fee_amount: Decimal,
    total_investment: Decimal,
) -> Decimal:
    """利益額 = 販売価格 - 販売手数料 - 総投資額"""
    return sell_price - sell_fee_amount - total_investment


def calculate_profit_margin_percent(profit_amount: Decimal, sell_price: Decimal) -> Decimal:
    """利益率/Margin(%) = 利益額 ÷ 販売価格 × 100（販売価格に対する利益割合）"""
    if sell_price <= ZERO:
        raise InvalidPriceInputError("sell_price must be greater than 0")
    return _round_percent(profit_amount / sell_price * PERCENT_MULTIPLIER)


def calculate_roi_percent(profit_amount: Decimal, total_investment: Decimal) -> Decimal:
    """ROI(%) = 利益額 ÷ 総投資額 × 100（投下資金に対する利益割合）"""
    if total_investment <= ZERO:
        raise InvalidPriceInputError("total_investment must be greater than 0")
    return _round_percent(profit_amount / total_investment * PERCENT_MULTIPLIER)


def _round_percent(value: Decimal) -> Decimal:
    return value.quantize(PERCENT_QUANTIZE, rounding=ROUND_HALF_UP)
