"""Confidence Engineの永続化層。confidence_weightsテーブルからの読み取りのみを担当する。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ConfidenceWeight


def get_active_weights(db: Session) -> list[ConfidenceWeight]:
    stmt = select(ConfidenceWeight).where(ConfidenceWeight.is_enabled.is_(True))
    return list(db.execute(stmt).scalars().all())
