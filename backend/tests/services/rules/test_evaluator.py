from decimal import Decimal
from uuid import uuid4

import pytest

from app.services.rules import evaluator
from app.services.rules.constants import DEFAULT_RULES
from app.services.rules.exceptions import UnknownConditionTypeError
from app.services.rules.schemas import PurchaseEvaluationInput, RuleDefinition


def _default_rule_definitions(**overrides_by_rule_name: dict) -> list[RuleDefinition]:
    """DEFAULT_RULES（seed_data.pyが実際に投入する内容と同一）からRuleDefinitionを組み立てる。

    overrides_by_rule_nameでrule_nameごとにis_enabled等を上書きできる。
    """
    definitions = []
    for row in DEFAULT_RULES:
        fields = {
            "rule_id": uuid4(),
            "rule_name": row["rule_name"],
            "condition_type": row["condition_type"],
            "threshold": row["threshold"],
            "is_enabled": True,
            "priority": row["priority"],
        }
        fields.update(overrides_by_rule_name.get(row["rule_name"], {}))
        definitions.append(RuleDefinition(**fields))
    return definitions


def test_evaluate_purchase_pass_scenario():
    """仕入価格10000円・総投資額11700円・販売価格20000円・販売手数料2000円・
    利益6300円・利益率31.5%・ROI53.8% のケース -> PASS(approved=True)。
    """
    rules = _default_rule_definitions()
    data = PurchaseEvaluationInput(
        card_id=uuid4(),
        profit_amount=Decimal("6300"),
        roi_percent=Decimal("53.8"),
        profit_margin_percent=Decimal("31.5"),
        market_source_priority=1,
    )

    result = evaluator.evaluate(rules, data)

    assert result.approved is True
    assert result.failed_rules == []
    assert set(result.passed_rules) == {
        "RULE_PROFIT_MIN",
        "RULE_ROI_MIN",
        "RULE_MARGIN_MIN",
        "RULE_MARKET_CONFIDENCE",
    }


def test_evaluate_purchase_reject_scenario():
    """利益額1000円・ROI10%・利益率5% のケース -> REJECT(approved=False)。"""
    rules = _default_rule_definitions()
    data = PurchaseEvaluationInput(
        card_id=uuid4(),
        profit_amount=Decimal("1000"),
        roi_percent=Decimal("10"),
        profit_margin_percent=Decimal("5"),
        market_source_priority=1,
    )

    result = evaluator.evaluate(rules, data)

    assert result.approved is False
    assert set(result.failed_rules) == {"RULE_PROFIT_MIN", "RULE_ROI_MIN", "RULE_MARGIN_MIN"}
    assert result.passed_rules == ["RULE_MARKET_CONFIDENCE"]


def test_market_confidence_rule_fails_when_source_priority_too_low_priority_number_too_high():
    """source_priority=4（将来マーケット等、閾値3を超える）はMARKET_CONFIDENCEのみ不合格。"""
    rules = _default_rule_definitions()
    data = PurchaseEvaluationInput(
        card_id=uuid4(),
        profit_amount=Decimal("6300"),
        roi_percent=Decimal("53.8"),
        profit_margin_percent=Decimal("31.5"),
        market_source_priority=4,
    )

    result = evaluator.evaluate(rules, data)

    assert result.approved is False
    assert result.failed_rules == ["RULE_MARKET_CONFIDENCE"]


def test_missing_market_source_priority_fails_closed():
    """market_source_priorityが未取得(None)の場合、安全側に倒してMARKET_CONFIDENCEを不合格にする。"""
    rules = _default_rule_definitions()
    data = PurchaseEvaluationInput(
        card_id=uuid4(),
        profit_amount=Decimal("6300"),
        roi_percent=Decimal("53.8"),
        profit_margin_percent=Decimal("31.5"),
        market_source_priority=None,
    )

    result = evaluator.evaluate(rules, data)

    assert result.approved is False
    assert "RULE_MARKET_CONFIDENCE" in result.failed_rules


def test_disabled_rule_is_skipped():
    rules = _default_rule_definitions(RULE_MARGIN_MIN={"is_enabled": False})
    data = PurchaseEvaluationInput(
        card_id=uuid4(),
        profit_amount=Decimal("6300"),
        roi_percent=Decimal("53.8"),
        profit_margin_percent=Decimal("1"),  # 本来は不合格の値だが、ルール自体を無効化している
        market_source_priority=1,
    )

    result = evaluator.evaluate(rules, data)

    assert result.approved is True
    assert "RULE_MARGIN_MIN" not in result.passed_rules
    assert "RULE_MARGIN_MIN" not in result.failed_rules


def test_unknown_condition_type_raises():
    rules = [
        RuleDefinition(
            rule_id=uuid4(),
            rule_name="RULE_UNKNOWN",
            condition_type="SOMETHING_UNDEFINED",
            threshold=Decimal("1"),
            is_enabled=True,
            priority=1,
        )
    ]
    data = PurchaseEvaluationInput(
        card_id=uuid4(),
        profit_amount=Decimal("1"),
        roi_percent=Decimal("1"),
        profit_margin_percent=Decimal("1"),
    )

    with pytest.raises(UnknownConditionTypeError):
        evaluator.evaluate(rules, data)
