from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class RecommendationResponseItem(BaseModel):
    card_id: UUID
    rank: int
    priority: str
    decision: str
    score: Decimal
    reasons: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class RecommendationListResponse(BaseModel):
    items: list[RecommendationResponseItem]
