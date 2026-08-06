from decimal import Decimal

from pydantic import BaseModel


class ProfitCalculationInput(BaseModel):
    """利益計算の入力。全て円建て（sell_fee_rateのみ割合、0.10 = 10%）。"""

    purchase_price: Decimal
    purchase_fee: Decimal = Decimal("0")
    shipping_cost: Decimal = Decimal("0")
    grading_fee: Decimal = Decimal("0")
    sell_price: Decimal
    sell_fee_rate: Decimal = Decimal("0")


class ProfitCalculationResult(BaseModel):
    total_investment: Decimal
    sell_fee_amount: Decimal
    profit_amount: Decimal
    profit_margin_percent: Decimal
    roi_percent: Decimal
