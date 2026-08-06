"""検知タイプ(opportunity_type)の識別子・初期閾値・深刻度のしきい値。

閾値そのもの(threshold)はDBのopportunity_rulesテーブルから取得する（DB駆動）。
ここに置くDEFAULT_RULESはseed_data.pyが初期投入する値の記録。
"""

from decimal import Decimal

OPPORTUNITY_PRICE_DROP = "PRICE_DROP"
OPPORTUNITY_PRICE_SPIKE = "PRICE_SPIKE"
OPPORTUNITY_MARKET_GAP = "MARKET_GAP"
OPPORTUNITY_SUPPLY_DROP = "SUPPLY_DROP"

DEFAULT_RULES = [
    # 現在価格が30日平均価格のthreshold%以下 -> 検知
    {"opportunity_type": OPPORTUNITY_PRICE_DROP, "threshold": Decimal("80")},
    # 7日間の価格変化率がthreshold%以上 -> 検知
    {"opportunity_type": OPPORTUNITY_PRICE_SPIKE, "threshold": Decimal("20")},
    # 複数市場間の価格差がthreshold%以上 -> 検知
    {"opportunity_type": OPPORTUNITY_MARKET_GAP, "threshold": Decimal("15")},
    # 出品数がthreshold%以上減少 -> 検知
    {"opportunity_type": OPPORTUNITY_SUPPLY_DROP, "threshold": Decimal("30")},
]

# 深刻度(severity)のしきい値（scoreは各検知タイプで「閾値をどれだけ超えているか」を表す0-100の値）
SEVERITY_HIGH_THRESHOLD = Decimal("50")
SEVERITY_MEDIUM_THRESHOLD = Decimal("20")
# SEVERITY_MEDIUM_THRESHOLD未満はLOW

# Confidence Engineのconfidence_scoreがこの値未満の場合、データの信頼性が低いとみなし
# severityを1段階下げる（HIGH→MEDIUM→LOW→LOW）。
LOW_CONFIDENCE_SEVERITY_DOWNGRADE_THRESHOLD = Decimal("50")
