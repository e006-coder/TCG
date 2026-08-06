"""配点(metric_name)の識別子・初期値・判定しきい値・スコア換算の基準値。

配点そのもの(max_points)はDBのdecision_weightsテーブルから取得する（DB駆動）。
ここに置くDEFAULT_WEIGHTSはseed_data.pyが初期投入する値の記録。
"""

from decimal import Decimal

METRIC_ROI = "ROI"
METRIC_PROFIT_AMOUNT = "PROFIT_AMOUNT"
METRIC_PRICE_ADVANTAGE = "PRICE_ADVANTAGE"
METRIC_MARKET_RELIABILITY = "MARKET_RELIABILITY"
METRIC_LIQUIDITY = "LIQUIDITY"

DEFAULT_WEIGHTS = [
    {"metric_name": METRIC_ROI, "max_points": Decimal("30")},
    {"metric_name": METRIC_PROFIT_AMOUNT, "max_points": Decimal("20")},
    {"metric_name": METRIC_PRICE_ADVANTAGE, "max_points": Decimal("20")},
    {"metric_name": METRIC_MARKET_RELIABILITY, "max_points": Decimal("15")},
    {"metric_name": METRIC_LIQUIDITY, "max_points": Decimal("15")},
]

# 判定しきい値（100点満点）
BUY_THRESHOLD = Decimal("80")
NEGOTIATE_THRESHOLD = Decimal("60")
HOLD_THRESHOLD = Decimal("40")
# HOLD_THRESHOLD未満はPASS

# ROI/利益額/価格優位性は「この値でmax_pointsに到達する」線形スケールの基準値。
TARGET_ROI_PERCENT = Decimal("60")
TARGET_PROFIT_AMOUNT = Decimal("6000")
TARGET_PRICE_ADVANTAGE_PERCENT = Decimal("15")

# Market Engineのsource_priorityの取りうる範囲（1=最も信頼できる ... N=将来マーケット）。
# 市場信頼性の配点はこの範囲で線形に減衰させる。
MIN_MARKET_SOURCE_PRIORITY = 1
MAX_MARKET_SOURCE_PRIORITY = 4

LIQUIDITY_SCORE_MAX = Decimal("100")
