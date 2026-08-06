from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel

from app.services.confidence.schemas import ConfidenceResult
from app.services.decision.schemas import DecisionResult, DecisionVerdict


class InventoryInfo(BaseModel):
    """在庫状況・資金拘束期間。呼び出し側（InventoryLot等）が算出済みの値を渡す
    （Recommendation Engine自身は在庫データの取得・集計を行わない）。
    """

    # 同一カードで既に保有している在庫ロットの数量（過剰在庫の回避に使う）
    existing_stock_quantity: int = 0
    # 資金拘束期間の見込み日数（仕入れてから現金化までの想定日数。回転の速さの代理指標）
    capital_lockup_days: int


class RecommendationCandidate(BaseModel):
    """順位付け対象の仕入候補1件分の入力。"""

    card_id: UUID
    decision_result: DecisionResult
    confidence_result: ConfidenceResult
    inventory_info: InventoryInfo


class RecommendationFactor(BaseModel):
    factor_name: str
    raw_score: Decimal
    points: Decimal
    max_points: Decimal


class RecommendationPriority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class RecommendationResult(BaseModel):
    card_id: UUID
    rank: int
    priority: RecommendationPriority
    decision: DecisionVerdict
    score: Decimal
    reasons: list[str]
    breakdown: list[RecommendationFactor] = []
