"""評価項目(metric_name)の識別子・初期配点・順位付けの基準値。

配点そのもの(max_points)はDBのrecommendation_weightsテーブルから取得する（DB駆動）。
ここに置くDEFAULT_WEIGHTSはseed_data.pyが初期投入する値の記録。
配点の内訳は仕様に明記されていなかったための暫定値。
"""

from decimal import Decimal

METRIC_DECISION_SCORE = "DECISION_SCORE"
METRIC_CONFIDENCE_SCORE = "CONFIDENCE_SCORE"
METRIC_INVENTORY_STATUS = "INVENTORY_STATUS"
METRIC_CAPITAL_LOCKUP = "CAPITAL_LOCKUP"

DEFAULT_WEIGHTS = [
    {"metric_name": METRIC_DECISION_SCORE, "max_points": Decimal("40")},
    {"metric_name": METRIC_CONFIDENCE_SCORE, "max_points": Decimal("25")},
    {"metric_name": METRIC_CAPITAL_LOCKUP, "max_points": Decimal("20")},
    {"metric_name": METRIC_INVENTORY_STATUS, "max_points": Decimal("15")},
]

# 優先度(priority)ラベルのしきい値（100点満点、仕様に明記されていなかったための暫定値）
PRIORITY_HIGH_THRESHOLD = Decimal("80")
PRIORITY_MEDIUM_THRESHOLD = Decimal("50")
# PRIORITY_MEDIUM_THRESHOLD未満はLOW

# 在庫状況: 同一カードの既存保有数量がこの件数以上ならINVENTORY_STATUSは0点（過剰在庫の回避）
STOCK_SATURATION_QUANTITY = 5

# 資金拘束期間: この日数以下なら満点、この日数以上なら0点、間は線形按分
TARGET_CAPITAL_LOCKUP_DAYS = 7
MAX_CAPITAL_LOCKUP_DAYS = 90

# 順位付けは「decisionの階層（BUY→NEGOTIATE→HOLD→PASS）」を第一キー、
# 「スコア降順」を第二キーとする。Rule不合格によるPASSは、スコア自体が
# 高くても仕入候補としては最下位に置く（decisionそのものは変更しない）。
DECISION_TIER_ORDER = {"BUY": 0, "NEGOTIATE": 1, "HOLD": 2, "PASS": 3}
