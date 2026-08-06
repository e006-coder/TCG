"""スコア計算の純粋関数群。DBアクセス・市場データ取得・価格計算・ルール判定・AIモデルは
一切行わない。Price Engine結果とMarket情報、DB駆動の配点(max_points)から得点を算出するのみ。
"""

from decimal import ROUND_HALF_UP, Decimal

from app.services.decision.constants import (
    LIQUIDITY_SCORE_MAX,
    MAX_MARKET_SOURCE_PRIORITY,
    METRIC_LIQUIDITY,
    METRIC_MARKET_RELIABILITY,
    METRIC_PRICE_ADVANTAGE,
    METRIC_PROFIT_AMOUNT,
    METRIC_ROI,
    MIN_MARKET_SOURCE_PRIORITY,
    TARGET_PRICE_ADVANTAGE_PERCENT,
    TARGET_PROFIT_AMOUNT,
    TARGET_ROI_PERCENT,
)
from app.services.decision.exceptions import MissingWeightConfigurationError
from app.services.decision.schemas import MarketInfo, ScoreBreakdownItem
from app.services.pricing.schemas import ProfitCalculationResult

ZERO = Decimal("0")
POINTS_QUANTIZE = Decimal("0.01")


def _round_points(value: Decimal) -> Decimal:
    # Decimalの除算は最大28桁の非終端小数を生みうるため、内訳表示・保存用に丸める。
    # 最終的なDecisionResult.scoreはservice.py側で別途整数に丸める。
    return value.quantize(POINTS_QUANTIZE, rounding=ROUND_HALF_UP)


def _linear_score(actual: Decimal, target: Decimal, max_points: Decimal) -> Decimal:
    """actualがtargetに到達していればmax_points満点。0未満にはならず、max_pointsで頭打ち。"""
    if actual <= ZERO or target <= ZERO:
        return ZERO
    raw = (actual / target) * max_points
    return _round_points(min(raw, max_points))


def score_roi(roi_percent: Decimal, max_points: Decimal) -> Decimal:
    return _linear_score(roi_percent, TARGET_ROI_PERCENT, max_points)


def score_profit_amount(profit_amount: Decimal, max_points: Decimal) -> Decimal:
    return _linear_score(profit_amount, TARGET_PROFIT_AMOUNT, max_points)


def score_price_advantage(price_advantage_percent: Decimal, max_points: Decimal) -> Decimal:
    return _linear_score(price_advantage_percent, TARGET_PRICE_ADVANTAGE_PERCENT, max_points)


def score_market_reliability(source_priority: int, max_points: Decimal) -> Decimal:
    """source_priority=1（最も信頼できる）で満点、優先順位が下がるほど線形に減衰する。"""
    clamped = max(MIN_MARKET_SOURCE_PRIORITY, min(source_priority, MAX_MARKET_SOURCE_PRIORITY))
    span = Decimal(MAX_MARKET_SOURCE_PRIORITY - MIN_MARKET_SOURCE_PRIORITY + 1)
    fraction = Decimal(MAX_MARKET_SOURCE_PRIORITY - clamped + 1) / span
    return _round_points(fraction * max_points)


def score_liquidity(liquidity_score: Decimal, max_points: Decimal) -> Decimal:
    clamped = max(ZERO, min(liquidity_score, LIQUIDITY_SCORE_MAX))
    return _round_points((clamped / LIQUIDITY_SCORE_MAX) * max_points)


def calculate_score(
    price_result: ProfitCalculationResult,
    market_info: MarketInfo,
    weights: dict[str, Decimal],
) -> tuple[Decimal, list[ScoreBreakdownItem]]:
    breakdown: list[ScoreBreakdownItem] = []
    total = ZERO

    metric_scorers = (
        (METRIC_ROI, lambda max_points: score_roi(price_result.roi_percent, max_points)),
        (
            METRIC_PROFIT_AMOUNT,
            lambda max_points: score_profit_amount(price_result.profit_amount, max_points),
        ),
        (
            METRIC_PRICE_ADVANTAGE,
            lambda max_points: score_price_advantage(
                market_info.price_advantage_percent, max_points
            ),
        ),
        (
            METRIC_MARKET_RELIABILITY,
            lambda max_points: score_market_reliability(market_info.source_priority, max_points),
        ),
        (
            METRIC_LIQUIDITY,
            lambda max_points: score_liquidity(market_info.liquidity_score, max_points),
        ),
    )

    for metric_name, compute in metric_scorers:
        if metric_name not in weights:
            raise MissingWeightConfigurationError(metric_name)
        max_points = weights[metric_name]
        points = compute(max_points)
        breakdown.append(
            ScoreBreakdownItem(metric_name=metric_name, points=points, max_points=max_points)
        )
        total += points

    return total, breakdown
