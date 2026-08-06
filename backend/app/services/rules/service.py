"""Rule Engine: AI仕入判断の前段で絶対条件を機械判定する。

- DB駆動型: 判定基準（閾値・有効/無効・優先順位）はrulesテーブルから取得する。
- 判定のみ担当。AI判断・市場価格取得は行わない。Price Engineの計算にも関与しない
  （呼び出し側がPrice Engineの計算結果をPurchaseEvaluationInputとして渡す）。
"""

from sqlalchemy.orm import Session

from app.services.rules import evaluator, repository
from app.services.rules.schemas import PurchaseEvaluationInput, RuleDefinition, RuleEvaluationResult


def _to_rule_definition(rule) -> RuleDefinition:
    return RuleDefinition(
        rule_id=rule.rule_id,
        rule_name=rule.rule_name,
        condition_type=rule.condition_type,
        threshold=rule.threshold,
        is_enabled=rule.is_enabled,
        priority=rule.priority,
    )


def evaluate_purchase(db: Session, data: PurchaseEvaluationInput) -> RuleEvaluationResult:
    rules = [_to_rule_definition(r) for r in repository.get_active_rules(db)]
    return evaluator.evaluate(rules, data)
