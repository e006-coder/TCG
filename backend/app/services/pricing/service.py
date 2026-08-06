"""Price Engine: 利益額・利益率(Margin)・ROIを計算する唯一のEngine。

利益率(Margin)とROIは別指標。
  - 利益率 = 利益額 ÷ 販売価格 × 100（販売価格に対する利益割合）
  - ROI    = 利益額 ÷ 総投資額 × 100（投下資金に対する利益割合）

このモジュールはDBアクセス・市場データ取得・AI判断・販売先推薦を一切行わない。
入力（ProfitCalculationInput）から出力（ProfitCalculationResult）を計算するだけの
純粋な計算処理のみを担当する。
"""

from app.services.pricing import calculator
from app.services.pricing.schemas import ProfitCalculationInput, ProfitCalculationResult


def calculate_profit(data: ProfitCalculationInput) -> ProfitCalculationResult:
    total_investment = calculator.calculate_total_investment(
        purchase_price=data.purchase_price,
        purchase_fee=data.purchase_fee,
        shipping_cost=data.shipping_cost,
        grading_fee=data.grading_fee,
    )
    sell_fee_amount = calculator.calculate_sell_fee_amount(
        sell_price=data.sell_price, sell_fee_rate=data.sell_fee_rate
    )
    profit_amount = calculator.calculate_profit_amount(
        sell_price=data.sell_price,
        sell_fee_amount=sell_fee_amount,
        total_investment=total_investment,
    )
    profit_margin_percent = calculator.calculate_profit_margin_percent(
        profit_amount, data.sell_price
    )
    roi_percent = calculator.calculate_roi_percent(profit_amount, total_investment)

    return ProfitCalculationResult(
        total_investment=total_investment,
        sell_fee_amount=sell_fee_amount,
        profit_amount=profit_amount,
        profit_margin_percent=profit_margin_percent,
        roi_percent=roi_percent,
    )
