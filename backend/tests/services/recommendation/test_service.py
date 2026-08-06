from decimal import Decimal
from uuid import uuid4

from app.services.confidence.schemas import ConfidenceGrade, ConfidenceResult
from app.services.decision.schemas import DecisionResult, DecisionVerdict
from app.services.recommendation.constants import DEFAULT_WEIGHTS
from app.services.recommendation.schemas import (
    InventoryInfo,
    RecommendationCandidate,
    RecommendationPriority,
)
from app.services.recommendation.service import evaluate


def _weights() -> dict[str, Decimal]:
    return {row["metric_name"]: row["max_points"] for row in DEFAULT_WEIGHTS}


def _decision(score: Decimal, verdict: DecisionVerdict) -> DecisionResult:
    return DecisionResult(score=score, decision=verdict, reasons=[], failed_rules=[])


def _confidence(score: Decimal, grade: ConfidenceGrade) -> ConfidenceResult:
    return ConfidenceResult(confidence_score=score, grade=grade, factors=[], breakdown=[])


def test_buy_candidate_ranks_first_with_high_priority():
    card_a = uuid4()
    card_b = uuid4()

    candidate_a = RecommendationCandidate(
        card_id=card_a,
        decision_result=_decision(Decimal("94"), DecisionVerdict.BUY),
        confidence_result=_confidence(Decimal("94"), ConfidenceGrade.HIGH),
        inventory_info=InventoryInfo(existing_stock_quantity=0, capital_lockup_days=5),
    )
    candidate_b = RecommendationCandidate(
        card_id=card_b,
        decision_result=_decision(Decimal("65"), DecisionVerdict.NEGOTIATE),
        confidence_result=_confidence(Decimal("60"), ConfidenceGrade.MEDIUM),
        inventory_info=InventoryInfo(existing_stock_quantity=2, capital_lockup_days=30),
    )

    results = evaluate([candidate_b, candidate_a], _weights())

    assert results[0].card_id == card_a
    assert results[0].rank == 1
    assert results[0].priority == RecommendationPriority.HIGH
    assert results[1].card_id == card_b
    assert results[1].rank == 2
    assert results[1].priority == RecommendationPriority.MEDIUM


def test_pass_candidate_ranks_last_despite_high_score():
    """Rule不合格でdecision=PASSになった候補は、スコアが高くても最下位・優先度LOWになる。"""
    card_negotiate = uuid4()
    card_pass = uuid4()

    negotiate_candidate = RecommendationCandidate(
        card_id=card_negotiate,
        decision_result=_decision(Decimal("65"), DecisionVerdict.NEGOTIATE),
        confidence_result=_confidence(Decimal("60"), ConfidenceGrade.MEDIUM),
        inventory_info=InventoryInfo(existing_stock_quantity=2, capital_lockup_days=30),
    )
    pass_candidate = RecommendationCandidate(
        card_id=card_pass,
        decision_result=_decision(
            Decimal("94"), DecisionVerdict.PASS
        ),  # Rule不合格で強制PASSだがスコアは高い
        confidence_result=_confidence(Decimal("80"), ConfidenceGrade.HIGH),
        inventory_info=InventoryInfo(existing_stock_quantity=0, capital_lockup_days=5),
    )

    results = evaluate([pass_candidate, negotiate_candidate], _weights())

    assert results[-1].card_id == card_pass
    assert results[-1].priority == RecommendationPriority.LOW
    assert results[-1].decision == DecisionVerdict.PASS
    # PASS候補の生スコア自体はNEGOTIATE候補より高いことを確認（順位付けがスコア単純比較でないことの証明）
    assert results[-1].score > results[0].score


def test_rank_is_sequential_starting_at_one():
    candidates = [
        RecommendationCandidate(
            card_id=uuid4(),
            decision_result=_decision(Decimal(str(score)), DecisionVerdict.BUY),
            confidence_result=_confidence(Decimal("80"), ConfidenceGrade.HIGH),
            inventory_info=InventoryInfo(existing_stock_quantity=0, capital_lockup_days=5),
        )
        for score in (90, 85, 95)
    ]

    results = evaluate(candidates, _weights())

    assert [r.rank for r in results] == [1, 2, 3]
    assert [r.score for r in results] == sorted((r.score for r in results), reverse=True)


def test_score_breakdown_sums_to_score():
    candidate = RecommendationCandidate(
        card_id=uuid4(),
        decision_result=_decision(Decimal("94"), DecisionVerdict.BUY),
        confidence_result=_confidence(Decimal("94"), ConfidenceGrade.HIGH),
        inventory_info=InventoryInfo(existing_stock_quantity=0, capital_lockup_days=5),
    )

    results = evaluate([candidate], _weights())

    breakdown_sum = sum((item.points for item in results[0].breakdown), Decimal("0"))
    assert results[0].score == breakdown_sum
