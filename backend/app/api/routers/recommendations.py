from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api import repository as api_repository
from app.api.schemas.recommendations import RecommendationListResponse, RecommendationResponseItem
from app.core.database import get_db

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationListResponse)
def list_recommendations(
    card_id: UUID | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> RecommendationListResponse:
    """POST /api/v1/analysis で保存されたRecommendation Engineの結果を新しい順に返す。"""
    rows = api_repository.get_recent_recommendations(db, card_id=card_id, limit=limit)
    return RecommendationListResponse(
        items=[RecommendationResponseItem.model_validate(row) for row in rows]
    )
