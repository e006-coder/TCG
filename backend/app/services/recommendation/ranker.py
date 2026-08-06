"""順位付けの純粋関数群。DBアクセス・価格計算・利益計算・Rule判定・AI判断は一切行わない。
Decision Engine結果・Confidence Engine結果・在庫情報から順位を決めるだけ。
decisionの値そのもの（BUY/NEGOTIATE/HOLD/PASS）は変更しない。
"""

from decimal import ROUND_HALF_UP, Decimal

from app.services.decision.schemas import DecisionVerdict
from app.services.recommendation.constants import (
    DECISION_TIER_ORDER,
    MAX_CAPITAL_LOCKUP_DAYS,
    METRIC_CAPITAL_LOCKUP,
    METRIC_CONFIDENCE_SCORE,
    METRIC_DECISION_SCORE,
    METRIC_INVENTORY_STATUS,
    PRIORITY_HIGH_THRESHOLD,
    PRIORITY_MEDIUM_THRESHOLD,
    STOCK_SATURATION_QUANTITY,
    TARGET_CAPITAL_LOCKUP_DAYS,
)
from app.services.recommendation.exceptions import MissingWeightConfigurationError
from app.services.recommendation.schemas import (
    RecommendationCandidate,
    RecommendationFactor,
    RecommendationPriority,
    RecommendationResult,
)

ZERO = Decimal("0")
HUNDRED = Decimal("100")
POINTS_QUANTIZE = Decimal("0.01")


def _round_points(value: Decimal) -> Decimal:
    return value.quantize(POINTS_QUANTIZE, rounding=ROUND_HALF_UP)


def score_decision(decision_score: Decimal, max_points: Decimal) -> Decimal:
    """Decision Engineのスコア(0-100)をそのまま配点に換算する。"""
    clamped = max(ZERO, min(decision_score, HUNDRED))
    return _round_points((clamped / HUNDRED) * max_points)


def score_confidence(confidence_score: Decimal, max_points: Decimal) -> Decimal:
    """Confidence Engineのスコア(0-100)をそのまま配点に換算する。"""
    clamped = max(ZERO, min(confidence_score, HUNDRED))
    return _round_points((clamped / HUNDRED) * max_points)


def score_inventory_status(existing_stock_quantity: int, max_points: Decimal) -> Decimal:
    """既存在庫が少ないほど高得点（過剰在庫の回避）。0件で満点、閾値以上で0点。"""
    if existing_stock_quantity <= 0:
        return max_points
    if existing_stock_quantity >= STOCK_SATURATION_QUANTITY:
        return ZERO
    fraction = Decimal(1) - Decimal(existing_stock_quantity) / Decimal(STOCK_SATURATION_QUANTITY)
    return _round_points(fraction * max_points)


def score_capital_lockup(capital_lockup_days: int, max_points: Decimal) -> Decimal:
    """資金拘束期間が短いほど高得点。目標日数以下で満点、上限日数以上で0点、間は線形按分。"""
    if capital_lockup_days <= TARGET_CAPITAL_LOCKUP_DAYS:
        return max_points
    if capital_lockup_days >= MAX_CAPITAL_LOCKUP_DAYS:
        return ZERO
    span = Decimal(MAX_CAPITAL_LOCKUP_DAYS - TARGET_CAPITAL_LOCKUP_DAYS)
    elapsed = Decimal(capital_lockup_days - TARGET_CAPITAL_LOCKUP_DAYS)
    fraction = Decimal(1) - (elapsed / span)
    return _round_points(fraction * max_points)


def calculate_score(
    candidate: RecommendationCandidate, weights: dict[str, Decimal]
) -> tuple[Decimal, list[RecommendationFactor]]:
    breakdown: list[RecommendationFactor] = []
    total = ZERO

    metric_scorers = (
        (METRIC_DECISION_SCORE, lambda mp: score_decision(candidate.decision_result.score, mp)),
        (
            METRIC_CONFIDENCE_SCORE,
            lambda mp: score_confidence(candidate.confidence_result.confidence_score, mp),
        ),
        (
            METRIC_INVENTORY_STATUS,
            lambda mp: score_inventory_status(candidate.inventory_info.existing_stock_quantity, mp),
        ),
        (
            METRIC_CAPITAL_LOCKUP,
            lambda mp: score_capital_lockup(candidate.inventory_info.capital_lockup_days, mp),
        ),
    )

    for metric_name, compute in metric_scorers:
        if metric_name not in weights:
            raise MissingWeightConfigurationError(metric_name)
        max_points = weights[metric_name]
        points = compute(max_points)
        breakdown.append(
            RecommendationFactor(
                factor_name=metric_name, raw_score=points, points=points, max_points=max_points
            )
        )
        total += points

    return total, breakdown


def build_reasons(
    candidate: RecommendationCandidate, breakdown: list[RecommendationFactor]
) -> list[str]:
    reasons = [f"{item.factor_name}: {item.points}/{item.max_points}点" for item in breakdown]
    reasons.append(
        f"Decision: {candidate.decision_result.decision.value}（スコア{candidate.decision_result.score}点）"
    )
    reasons.append(
        f"Confidence: {candidate.confidence_result.grade.value}（{candidate.confidence_result.confidence_score}点）"
    )
    return reasons


def _score_to_priority(score: Decimal, decision: DecisionVerdict) -> RecommendationPriority:
    if decision == DecisionVerdict.PASS:
        # Rule不合格等でPASSになった候補は、スコアがどれだけ高くても仕入対象として推奨しない。
        return RecommendationPriority.LOW
    if score >= PRIORITY_HIGH_THRESHOLD:
        return RecommendationPriority.HIGH
    if score >= PRIORITY_MEDIUM_THRESHOLD:
        return RecommendationPriority.MEDIUM
    return RecommendationPriority.LOW


def rank_candidates(
    scored_candidates: list[
        tuple[RecommendationCandidate, Decimal, list[RecommendationFactor], list[str]]
    ],
) -> list[RecommendationResult]:
    """decisionの階層（BUY→NEGOTIATE→HOLD→PASS）を第一キー、スコア降順を第二キーに並べ替える。"""

    def sort_key(
        item: tuple[RecommendationCandidate, Decimal, list[RecommendationFactor], list[str]],
    ):
        candidate, score, _, _ = item
        tier = DECISION_TIER_ORDER.get(
            candidate.decision_result.decision.value, len(DECISION_TIER_ORDER)
        )
        return (tier, -score)

    ordered = sorted(scored_candidates, key=sort_key)

    results: list[RecommendationResult] = []
    for rank, (candidate, score, breakdown, reasons) in enumerate(ordered, start=1):
        results.append(
            RecommendationResult(
                card_id=candidate.card_id,
                rank=rank,
                priority=_score_to_priority(score, candidate.decision_result.decision),
                decision=candidate.decision_result.decision,
                score=score,
                reasons=reasons,
                breakdown=breakdown,
            )
        )
    return results
