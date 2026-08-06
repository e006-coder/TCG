"""説明文に「何を含めるか」を決める閾値。ここでの判定はあくまで説明の切り口を
選ぶためのものであり、BUY/PASS等の判断そのものやスコアを変更するものではない
（判断・スコアはDecision Engine / Confidence Engine側で既に確定済み）。
"""

from decimal import Decimal

# ROI評価（Decision EngineのTARGET_ROI_PERCENT=60と整合させた区分）
ROI_EXCELLENT_THRESHOLD = Decimal("50")
ROI_GOOD_THRESHOLD = Decimal("30")
ROI_FAIR_THRESHOLD = Decimal("15")

# 利益額評価
PROFIT_EXCELLENT_THRESHOLD = Decimal("5000")
PROFIT_GOOD_THRESHOLD = Decimal("3000")
PROFIT_FAIR_THRESHOLD = Decimal("1000")

# 利益率(Margin)評価
MARGIN_EXCELLENT_THRESHOLD = Decimal("30")
MARGIN_GOOD_THRESHOLD = Decimal("20")
MARGIN_FAIR_THRESHOLD = Decimal("10")

# リスク: Confidence不足
CONFIDENCE_RISK_THRESHOLD = Decimal("70")

# リスク: 市場データ不足（Confidence EngineのDATA_VOLUME素点がこの値未満）
DATA_VOLUME_RISK_THRESHOLD = Decimal("60")

# リスク: 仮評価項目（Confidence Engine側で「仮実装」と明記されている指標名）
PROVISIONAL_CONFIDENCE_METRICS = frozenset({"MARKET_CONSENSUS"})
