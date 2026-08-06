"""Opportunity Engineの永続化層。opportunity_rulesテーブルからの読み取りのみを担当する。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OpportunityRule


def get_active_rules(db: Session) -> list[OpportunityRule]:
    stmt = select(OpportunityRule).where(OpportunityRule.is_enabled.is_(True))
    return list(db.execute(stmt).scalars().all())
