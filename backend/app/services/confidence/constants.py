"""評価項目(metric_name)の識別子・初期配点・採点基準。

配点そのもの(max_points)はDBのconfidence_weightsテーブルから取得する（DB駆動）。
ここに置くDEFAULT_WEIGHTSはseed_data.pyが初期投入する値の記録。
配点の内訳（30/30/20/20）は仕様に明記されていなかったための暫定値。
"""

from datetime import timedelta
from decimal import Decimal

METRIC_MARKET_SOURCE = "MARKET_SOURCE"
METRIC_DATA_FRESHNESS = "DATA_FRESHNESS"
METRIC_DATA_VOLUME = "DATA_VOLUME"
METRIC_MARKET_CONSENSUS = "MARKET_CONSENSUS"

DEFAULT_WEIGHTS = [
    {"metric_name": METRIC_MARKET_SOURCE, "max_points": Decimal("30")},
    {"metric_name": METRIC_DATA_FRESHNESS, "max_points": Decimal("30")},
    {"metric_name": METRIC_DATA_VOLUME, "max_points": Decimal("20")},
    {"metric_name": METRIC_MARKET_CONSENSUS, "max_points": Decimal("20")},
]

# 信頼度グレードのしきい値（100点満点、仕様に明記されていなかったための暫定値）
GRADE_HIGH_THRESHOLD = Decimal("80")
GRADE_MEDIUM_THRESHOLD = Decimal("50")
# GRADE_MEDIUM_THRESHOLD未満はLOW

# 1. Market Source信頼度: source_priority -> 0-100点
MARKET_SOURCE_PRIORITY_SCORES: dict[int, Decimal] = {
    1: Decimal("100"),
    2: Decimal("80"),
    3: Decimal("60"),
    4: Decimal("40"),
}
# 未知の優先順位（4より粗い将来マーケット等）はpriority=4と同じ扱いにする。
MARKET_SOURCE_FALLBACK_SCORE = Decimal("40")

# 2. データ鮮度: captured_atからの経過時間 -> 0-100点
FRESHNESS_WITHIN_24H = timedelta(hours=24)
FRESHNESS_WITHIN_7D = timedelta(days=7)
FRESHNESS_WITHIN_30D = timedelta(days=30)
FRESHNESS_SCORE_24H = Decimal("100")
FRESHNESS_SCORE_7D = Decimal("80")
FRESHNESS_SCORE_30D = Decimal("50")
FRESHNESS_SCORE_OLDER = Decimal("30")

# 3. データ件数: 件数 -> 0-100点
VOLUME_THRESHOLDS: list[tuple[int, Decimal]] = [
    (100, Decimal("100")),
    (50, Decimal("80")),
    (10, Decimal("60")),
    (1, Decimal("40")),
]
VOLUME_SCORE_BELOW_MIN = Decimal("0")

# 4. 市場一致度: 複数市場価格の乖離率から算出（仮実装）。
#    データ不足（価格点が2件未満）の場合は中立値を返す。
MARKET_CONSENSUS_DEFAULT_SCORE = Decimal("70")
# spread(%) = (max-min)/mean*100。この乖離率で0点になるまで線形に減点する。
MARKET_CONSENSUS_ZERO_SCORE_SPREAD_PERCENT = Decimal("50")
