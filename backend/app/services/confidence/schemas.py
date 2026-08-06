from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel


class ConfidenceEvaluationInput(BaseModel):
    """Confidence Engineへの入力。市場データ・価格情報・取引情報はすでに取得済みのものを
    呼び出し側が渡す（Confidence Engine自身はデータを取得しない）。
    """

    # Market Engineのsource_priority（1=SNKRDUNK成約 ... 4=将来マーケット）
    source_priority: int
    # この価格情報が取得された時刻
    captured_at: datetime
    # 価格情報の件数（成約件数+出品件数等、呼び出し側が定義した「データ件数」）
    data_count: int
    # 複数マーケットの価格（市場一致度の算出に使用）。1件以下の場合は算出不能として中立値を返す。
    market_price_points: list[Decimal] = []


class ConfidenceFactor(BaseModel):
    factor_name: str
    raw_score: Decimal  # 0-100（重み付け前の素点）
    points: Decimal  # 配点に応じた加重後の得点
    max_points: Decimal


class ConfidenceGrade(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ConfidenceResult(BaseModel):
    confidence_score: Decimal
    grade: ConfidenceGrade
    factors: list[str]
    breakdown: list[ConfidenceFactor] = []
