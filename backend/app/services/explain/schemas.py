from uuid import UUID

from pydantic import BaseModel

from app.services.confidence.schemas import ConfidenceResult
from app.services.decision.schemas import DecisionResult, DecisionVerdict
from app.services.pricing.schemas import ProfitCalculationResult
from app.services.rules.schemas import RuleEvaluationResult


class ExplainInput(BaseModel):
    """Explain Engineへの入力。他Engineがすでに確定した結果を受け取るだけで、
    Explain Engine自身は価格計算・利益計算・Rule判定・BUY/PASS判断・スコア算出を
    一切行わない。
    """

    judge_id: UUID | None = None  # 対応するjudge_historiesの行（あれば、監査ログ紐付け用）
    price_result: ProfitCalculationResult
    rule_result: RuleEvaluationResult
    decision_result: DecisionResult
    confidence_result: ConfidenceResult


class ExplainResult(BaseModel):
    decision: DecisionVerdict
    summary: str
    reasons: list[str]
    risks: list[str]
