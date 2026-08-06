from decimal import Decimal

from app.services.confidence.schemas import ConfidenceFactor, ConfidenceGrade, ConfidenceResult
from app.services.decision.schemas import DecisionResult, DecisionVerdict, ScoreBreakdownItem
from app.services.explain.schemas import ExplainInput
from app.services.explain.service import explain
from app.services.pricing.schemas import ProfitCalculationResult
from app.services.rules.schemas import RuleEvaluationResult


def _price_result(profit_amount, margin_percent, roi_percent) -> ProfitCalculationResult:
    return ProfitCalculationResult(
        total_investment=Decimal("11700"),
        sell_fee_amount=Decimal("2000"),
        profit_amount=profit_amount,
        profit_margin_percent=margin_percent,
        roi_percent=roi_percent,
    )


def _confidence_result(
    score: Decimal, grade: ConfidenceGrade, breakdown: list[ConfidenceFactor]
) -> ConfidenceResult:
    return ConfidenceResult(
        confidence_score=score,
        grade=grade,
        factors=[f"{f.factor_name}: {f.raw_score}/100点" for f in breakdown],
        breakdown=breakdown,
    )


def test_explain_buy_case_generates_buy_reasons():
    """ROI53.8% / 利益6300円 / Confidence94 のケース -> BUY理由が生成される。"""
    price_result = _price_result(Decimal("6300"), Decimal("31.5"), Decimal("53.8"))
    rule_result = RuleEvaluationResult(
        approved=True,
        passed_rules=[
            "RULE_PROFIT_MIN",
            "RULE_ROI_MIN",
            "RULE_MARGIN_MIN",
            "RULE_MARKET_CONFIDENCE",
        ],
        failed_rules=[],
    )
    decision_result = DecisionResult(
        score=Decimal("94"),
        decision=DecisionVerdict.BUY,
        reasons=["総合スコア94点 → BUY"],
        failed_rules=[],
        score_breakdown=[
            ScoreBreakdownItem(metric_name="ROI", points=Decimal("26.9"), max_points=Decimal("30"))
        ],
    )
    confidence_result = _confidence_result(
        Decimal("94"),
        ConfidenceGrade.HIGH,
        [
            ConfidenceFactor(
                factor_name="MARKET_SOURCE",
                raw_score=Decimal("100"),
                points=Decimal("30"),
                max_points=Decimal("30"),
            ),
            ConfidenceFactor(
                factor_name="DATA_VOLUME",
                raw_score=Decimal("100"),
                points=Decimal("20"),
                max_points=Decimal("20"),
            ),
        ],
    )
    data = ExplainInput(
        price_result=price_result,
        rule_result=rule_result,
        decision_result=decision_result,
        confidence_result=confidence_result,
    )

    result = explain(data)

    assert result.decision == DecisionVerdict.BUY
    assert "BUY" in result.summary
    assert len(result.reasons) == 5
    assert any("ROI" in r for r in result.reasons)
    assert any("利益額" in r for r in result.reasons)
    assert any("利益率" in r for r in result.reasons)
    assert any("市場信頼度" in r for r in result.reasons)
    assert any("Rule結果" in r for r in result.reasons)


def test_explain_pass_case_from_rule_failure_generates_pass_reasons():
    """Rule失敗のケース -> PASS理由が生成される。"""
    price_result = _price_result(Decimal("1000"), Decimal("5"), Decimal("10"))
    rule_result = RuleEvaluationResult(
        approved=False,
        passed_rules=["RULE_MARKET_CONFIDENCE"],
        failed_rules=["RULE_PROFIT_MIN", "RULE_ROI_MIN", "RULE_MARGIN_MIN"],
    )
    decision_result = DecisionResult(
        score=Decimal("94"),
        decision=DecisionVerdict.PASS,
        reasons=["Rule Engine不合格のため自動PASS"],
        failed_rules=rule_result.failed_rules,
        score_breakdown=[],
    )
    confidence_result = _confidence_result(Decimal("94"), ConfidenceGrade.HIGH, [])
    data = ExplainInput(
        price_result=price_result,
        rule_result=rule_result,
        decision_result=decision_result,
        confidence_result=confidence_result,
    )

    result = explain(data)

    assert result.decision == DecisionVerdict.PASS
    assert "PASS" in result.summary
    assert any("Rule結果" in r and "不合格" in r for r in result.reasons)
    assert any("RULE_PROFIT_MIN" in r for r in result.reasons)


def test_explain_risks_include_confidence_shortage_and_provisional_metric():
    price_result = _price_result(Decimal("6300"), Decimal("31.5"), Decimal("53.8"))
    rule_result = RuleEvaluationResult(approved=True, passed_rules=[], failed_rules=[])
    decision_result = DecisionResult(
        score=Decimal("60"),
        decision=DecisionVerdict.NEGOTIATE,
        reasons=[],
        failed_rules=[],
        score_breakdown=[],
    )
    confidence_result = _confidence_result(
        Decimal("55"),  # < CONFIDENCE_RISK_THRESHOLD(70) -> risk
        ConfidenceGrade.MEDIUM,
        [
            ConfidenceFactor(
                factor_name="DATA_VOLUME",
                raw_score=Decimal("40"),
                points=Decimal("8"),
                max_points=Decimal("20"),
            ),
            ConfidenceFactor(
                factor_name="MARKET_CONSENSUS",
                raw_score=Decimal("70"),
                points=Decimal("14"),
                max_points=Decimal("20"),
            ),
        ],
    )
    data = ExplainInput(
        price_result=price_result,
        rule_result=rule_result,
        decision_result=decision_result,
        confidence_result=confidence_result,
    )

    result = explain(data)

    assert any("Confidence不足" in r for r in result.risks)
    assert any("市場データ不足" in r for r in result.risks)
    assert any("仮評価項目" in r for r in result.risks)


def test_explain_does_not_mutate_decision_or_score():
    """Explain EngineがDecisionResultのdecision/scoreを書き換えないことを確認する。"""
    price_result = _price_result(Decimal("6300"), Decimal("31.5"), Decimal("53.8"))
    rule_result = RuleEvaluationResult(approved=True, passed_rules=[], failed_rules=[])
    decision_result = DecisionResult(
        score=Decimal("94"),
        decision=DecisionVerdict.BUY,
        reasons=[],
        failed_rules=[],
        score_breakdown=[],
    )
    confidence_result = _confidence_result(Decimal("94"), ConfidenceGrade.HIGH, [])
    data = ExplainInput(
        price_result=price_result,
        rule_result=rule_result,
        decision_result=decision_result,
        confidence_result=confidence_result,
    )

    explain(data)

    assert decision_result.decision == DecisionVerdict.BUY
    assert decision_result.score == Decimal("94")
