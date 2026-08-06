from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class OpportunityResponseItem(BaseModel):
    card_id: UUID
    opportunity_type: str
    severity: str
    score: Decimal
    reasons: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class OpportunityListResponse(BaseModel):
    items: list[OpportunityResponseItem]
