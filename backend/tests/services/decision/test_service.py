from decimal import ROUND_HALF_UP, Decimal

from app.services.decision.constants import DEFAULT_WEIGHTS
from app.services.decision.schemas import DecisionInput, DecisionVerdict, MarketInfo
from app.services.decision.service import evaluate
from app.services.pricing.schemas import ProfitCalculationResult
from app.services.rules.schemas import RuleEvaluationResult


def _weights() -> dict[str, Decimal]:
    return {row["metric_name"]: row["max_points"] for row in DEFAULT_WEIGHTS}


def _approved_rule_result() -> RuleEvaluationResult:
    return RuleEvaluationResult(
        approved=True,
        passed_rules=[
            "RULE_PROFIT_MIN",
            "RULE_ROI_MIN",
            "RULE_MARGIN_MIN",
            "RULE_MARKET_CONFIDENCE",
        ],
        failed_rules=[],
    )


def test_evaluate_buy_scenario():
    """ROI53.8% / 利益6300円 / 利益率31.5% / 市場信頼性良好（source_priority=1、
    価格優位性15%、流動性80）のケース -> score80以上・decision BUY。
    """
    price_result = ProfitCalculationResult(
        total_investment=Decimal("11700"),
        sell_fee_amount=Decimal("2000"),
        profit_amount=Decimal("6300"),
        profit_margin_percent=Decimal("31.5"),
        roi_percent=Decimal("53.8"),
    )
    market_info = MarketInfo(
        source_priority=1,
        price_advantage_percent=Decimal("15"),
        liquidity_score=Decimal("80"),
    )
    data = DecisionInput(
        price_result=price_result, rule_result=_approved_rule_result(), market_info=market_info
    )

    result = evaluate(data, _weights())

    assert result.score >= Decimal("80")
    assert result.decision == DecisionVerdict.BUY
    assert result.failed_rules == []


def test_evaluate_rule_engine_fail_forces_pass_even_with_high_score():
    price_result = ProfitCalculationResult(
        total_investment=Decimal("11700"),
        sell_fee_amount=Decimal("2000"),
        profit_amount=Decimal("6300"),
        profit_margin_percent=Decimal("31.5"),
        roi_percent=Decimal("53.8"),
    )
    market_info = MarketInfo(
        source_priority=1,
        price_advantage_percent=Decimal("15"),
        liquidity_score=Decimal("80"),
    )
    rule_result = RuleEvaluationResult(
        approved=False,
        passed_rules=["RULE_MARKET_CONFIDENCE"],
        failed_rules=["RULE_PROFIT_MIN"],
    )
    data = DecisionInput(
        price_result=price_result, rule_result=rule_result, market_info=market_info
    )

    result = evaluate(data, _weights())

    assert result.decision == DecisionVerdict.PASS
    assert result.failed_rules == ["RULE_PROFIT_MIN"]
    # スコア自体は監査用に算出されたまま残る（高得点でもRule不合格ならPASS）
    assert result.score >= Decimal("80")


def test_evaluate_low_score_scenario_results_in_pass():
    price_result = ProfitCalculationResult(
        total_investment=Decimal("11700"),
        sell_fee_amount=Decimal("200"),
        profit_amount=Decimal("100"),
        profit_margin_percent=Decimal("1"),
        roi_percent=Decimal("1"),
    )
    market_info = MarketInfo(
        source_priority=4,
        price_advantage_percent=Decimal("0"),
        liquidity_score=Decimal("5"),
    )
    rule_result = RuleEvaluationResult(approved=True, passed_rules=[], failed_rules=[])
    data = DecisionInput(
        price_result=price_result, rule_result=rule_result, market_info=market_info
    )

    result = evaluate(data, _weights())

    assert result.score < Decimal("40")
    assert result.decision == DecisionVerdict.PASS


def test_score_breakdown_sums_to_total_score():
    price_result = ProfitCalculationResult(
        total_investment=Decimal("11700"),
        sell_fee_amount=Decimal("2000"),
        profit_amount=Decimal("6300"),
        profit_margin_percent=Decimal("31.5"),
        roi_percent=Decimal("53.8"),
    )
    market_info = MarketInfo(
        source_priority=1, price_advantage_percent=Decimal("15"), liquidity_score=Decimal("80")
    )
    data = DecisionInput(
        price_result=price_result, rule_result=_approved_rule_result(), market_info=market_info
    )

    result = evaluate(data, _weights())

    breakdown_sum = sum((item.points for item in result.score_breakdown), Decimal("0"))
    assert result.score == breakdown_sum.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    assert len(result.score_breakdown) == 5
