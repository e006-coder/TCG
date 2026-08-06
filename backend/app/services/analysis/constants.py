"""Application Layer（Orchestrator）の定数。

判定ロジックや計算式はここには置かない（各Engineの責務）。ここにあるのは
Engine間のデータ受け渡しで値が欠けている場合の既定値のみ。
"""

from decimal import Decimal

# Card Identity Engineの解決に用いる最大候補数（曖昧解決時のエラーメッセージ用）
IDENTITY_ERROR_CANDIDATE_LIMIT = 5

# 市場に価格データが一切ない場合、Confidence Engineへ渡すdata_countの既定値
DEFAULT_DATA_COUNT_WHEN_NO_MARKET_DATA = 0

# Market Engineにデータがない場合、Confidence Engineへ渡すsource_priorityの既定値
# （最も信頼度が低い将来マーケット相当として扱う）
DEFAULT_SOURCE_PRIORITY_WHEN_NO_MARKET_DATA = 4

ZERO = Decimal("0")
