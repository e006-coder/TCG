"""Decision Engineの永続化層。decision_weightsテーブルからの読み取りのみを担当する。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DecisionWeight


def get_active_weights(db: Session) -> list[DecisionWeight]:
    stmt = select(DecisionWeight).where(DecisionWeight.is_enabled.is_(True))
    return list(db.execute(stmt).scalars().all())
