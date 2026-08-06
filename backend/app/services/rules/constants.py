"""condition_typeの識別子と初期ルール定義。

condition_typeの命名規則: 末尾が "_MIN" の場合は「実測値 >= 閾値」、
"_MAX" の場合は「実測値 <= 閾値」としてevaluator.pyが機械的に解釈する。
新しい指標を追加する場合はevaluator.pyに実測値の取り出し方を1箇所追加するだけでよい
（各ルールの閾値・有効/無効・優先順位はDBのrulesテーブル側で管理し、コード変更は不要）。
"""

from decimal import Decimal

CONDITION_PROFIT_MIN = "PROFIT_MIN"
CONDITION_ROI_MIN = "ROI_MIN"
CONDITION_MARGIN_MIN = "MARGIN_MIN"
CONDITION_MARKET_SOURCE_PRIORITY_MAX = "MARKET_SOURCE_PRIORITY_MAX"

# 初期ルール（seed_data.pyから投入する）。DB投入後はrulesテーブル側で
# threshold/is_enabled/priorityを変更でき、この定義自体は初期値の記録として残す。
DEFAULT_RULES = [
    {
        "rule_name": "RULE_PROFIT_MIN",
        "condition_type": CONDITION_PROFIT_MIN,
        "threshold": Decimal("3000"),
        "priority": 1,
    },
    {
        "rule_name": "RULE_ROI_MIN",
        "condition_type": CONDITION_ROI_MIN,
        "threshold": Decimal("30"),
        "priority": 2,
    },
    {
        "rule_name": "RULE_MARGIN_MIN",
        "condition_type": CONDITION_MARGIN_MIN,
        "threshold": Decimal("20"),
        "priority": 3,
    },
    {
        "rule_name": "RULE_MARKET_CONFIDENCE",
        "condition_type": CONDITION_MARKET_SOURCE_PRIORITY_MAX,
        "threshold": Decimal("3"),
        "priority": 4,
    },
]
