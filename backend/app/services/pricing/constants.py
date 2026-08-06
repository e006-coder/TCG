from decimal import Decimal

PERCENT_MULTIPLIER = Decimal("100")

# 利益率・ROIは小数第1位に丸める（例: 53.846...% -> 53.8%）
PERCENT_QUANTIZE = Decimal("0.1")

ZERO = Decimal("0")
