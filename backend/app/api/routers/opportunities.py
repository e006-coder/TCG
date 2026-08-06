from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api import repository as api_repository
from app.api.schemas.opportunities import OpportunityListResponse, OpportunityResponseItem
from app.core.database import get_db

router = APIRouter(prefix="/opportunities", tags=["opportunities"])


@router.get("", response_model=OpportunityListResponse)
def list_opportunities(
    card_id: UUID | None = None,
    severity: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> OpportunityListResponse:
    """POST /api/v1/analysis で保存されたOpportunity Engineの検知結果を新しい順に返す。"""
    rows = api_repository.get_recent_opportunities(
        db, card_id=card_id, severity=severity, limit=limit
    )
    return OpportunityListResponse(
        items=[OpportunityResponseItem.model_validate(row) for row in rows]
    )
