"""ルール評価の純粋ロジック。DBアクセス・市場データ取得・AI判断は一切行わない。

condition_typeごとに「入力から実測値を取り出す方法」だけをコードで定義し、
「MIN系は実測値>=閾値、MAX系は実測値<=閾値」という比較則を機械的に適用する。
閾値・有効/無効・評価順序はすべて呼び出し側が渡すRuleDefinition（rulesテーブル由来）に従う。
"""

from decimal import Decimal

from app.services.rules.constants import (
    CONDITION_MARGIN_MIN,
    CONDITION_MARKET_SOURCE_PRIORITY_MAX,
    CONDITION_PROFIT_MIN,
    CONDITION_ROI_MIN,
)
from app.services.rules.exceptions import UnknownConditionTypeError
from app.services.rules.schemas import (
    PurchaseEvaluationInput,
    RuleCheckDetail,
    RuleDefinition,
    RuleEvaluationResult,
)

_KNOWN_CONDITION_TYPES = {
    CONDITION_PROFIT_MIN,
    CONDITION_ROI_MIN,
    CONDITION_MARGIN_MIN,
    CONDITION_MARKET_SOURCE_PRIORITY_MAX,
}


def _extract_actual_value(condition_type: str, data: PurchaseEvaluationInput) -> Decimal | None:
    if condition_type == CONDITION_PROFIT_MIN:
        return data.profit_amount
    if condition_type == CONDITION_ROI_MIN:
        return data.roi_percent
    if condition_type == CONDITION_MARGIN_MIN:
        return data.profit_margin_percent
    if condition_type == CONDITION_MARKET_SOURCE_PRIORITY_MAX:
        return (
            Decimal(data.market_source_priority)
            if data.market_source_priority is not None
            else None
        )
    raise UnknownConditionTypeError(condition_type)


def _passes(condition_type: str, actual_value: Decimal | None, threshold: Decimal) -> bool:
    if actual_value is None:
        # 実測値が取得できない場合は安全側（不合格）に倒す。
        return False
    if condition_type not in _KNOWN_CONDITION_TYPES:
        raise UnknownConditionTypeError(condition_type)
    if condition_type.endswith("_MIN"):
        return actual_value >= threshold
    if condition_type.endswith("_MAX"):
        return actual_value <= threshold
    raise UnknownConditionTypeError(condition_type)


def evaluate(rules: list[RuleDefinition], data: PurchaseEvaluationInput) -> RuleEvaluationResult:
    passed_rules: list[str] = []
    failed_rules: list[str] = []
    details: list[RuleCheckDetail] = []

    for rule in sorted((r for r in rules if r.is_enabled), key=lambda r: r.priority):
        actual_value = _extract_actual_value(rule.condition_type, data)
        passed = _passes(rule.condition_type, actual_value, rule.threshold)

        details.append(
            RuleCheckDetail(
                rule_name=rule.rule_name,
                condition_type=rule.condition_type,
                threshold=rule.threshold,
                actual_value=actual_value,
                passed=passed,
            )
        )
        (passed_rules if passed else failed_rules).append(rule.rule_name)

    return RuleEvaluationResult(
        approved=len(failed_rules) == 0,
        passed_rules=passed_rules,
        failed_rules=failed_rules,
        details=details,
    )
