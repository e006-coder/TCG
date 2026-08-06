from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel

from app.services.confidence.schemas import ConfidenceResult
from app.services.recommendation.schemas import RecommendationResult


class MarketPriceInput(BaseModel):
    """検知に使う市場価格情報。呼び出し側（Market Engine等）が算出済みの値を渡す
    （Opportunity Engine自身は価格取得・価格計算を行わない）。
    """

    current_price: Decimal
    average_30d_price: Decimal | None = None
    price_7d_ago: Decimal | None = None
    listing_count_current: int | None = None
    listing_count_previous: int | None = None
    # 複数マーケットプレイスの現在価格（MARKET_GAP検知用）
    market_prices: list[Decimal] = []


class OpportunityInput(BaseModel):
    card_id: UUID
    market_price: MarketPriceInput
    recommendation_result: RecommendationResult | None = None
    confidence_result: ConfidenceResult | None = None


class OpportunitySeverity(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class OpportunityResult(BaseModel):
    card_id: UUID
    opportunity_type: str
    severity: OpportunitySeverity
    score: Decimal
    reasons: list[str]
