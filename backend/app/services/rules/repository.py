"""Rule Engineの永続化層。rulesテーブルからの読み取りのみを担当する。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Rule


def get_active_rules(db: Session) -> list[Rule]:
    """有効なルールを優先順位(priority昇順)で返す。"""
    stmt = select(Rule).where(Rule.is_enabled.is_(True)).order_by(Rule.priority.asc())
    return list(db.execute(stmt).scalars().all())
