"""Recommendation Engineの永続化層。recommendation_weightsテーブルからの読み取りのみを担当する。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RecommendationWeight


def get_active_weights(db: Session) -> list[RecommendationWeight]:
    stmt = select(RecommendationWeight).where(RecommendationWeight.is_enabled.is_(True))
    return list(db.execute(stmt).scalars().all())
