"""Explain Engineの永続化層。生成済みの説明結果をexplain_logsへ保存するのみを担当する
（判断・スコア・reasons/risksの中身はここでは一切決定しない）。
"""

from uuid import UUID

from sqlalchemy.orm import Session

from app.models import ExplainLog
from app.services.explain.schemas import ExplainResult


def save_explain_log(db: Session, judge_id: UUID | None, result: ExplainResult) -> ExplainLog:
    row = ExplainLog(
        judge_id=judge_id,
        decision=result.decision.value,
        summary=result.summary,
        reasons=result.reasons,
        risks=result.risks,
    )
    db.add(row)
    db.flush()
    return row
