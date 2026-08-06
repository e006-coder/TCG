"""信頼度スコア計算の純粋関数群。DBアクセス・価格計算・利益計算・Rule判定・
BUY/PASS判断・AIモデルは一切行わない。データの信用度評価のみを担当する。
"""

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from app.services.confidence.constants import (
    FRESHNESS_SCORE_7D,
    FRESHNESS_SCORE_24H,
    FRESHNESS_SCORE_30D,
    FRESHNESS_SCORE_OLDER,
    FRESHNESS_WITHIN_7D,
    FRESHNESS_WITHIN_24H,
    FRESHNESS_WITHIN_30D,
    MARKET_CONSENSUS_DEFAULT_SCORE,
    MARKET_CONSENSUS_ZERO_SCORE_SPREAD_PERCENT,
    MARKET_SOURCE_FALLBACK_SCORE,
    MARKET_SOURCE_PRIORITY_SCORES,
    VOLUME_SCORE_BELOW_MIN,
    VOLUME_THRESHOLDS,
)

ZERO = Decimal("0")
HUNDRED = Decimal("100")
POINTS_QUANTIZE = Decimal("0.01")


def _round_points(value: Decimal) -> Decimal:
    return value.quantize(POINTS_QUANTIZE, rounding=ROUND_HALF_UP)


def score_market_source(source_priority: int) -> Decimal:
    """Market Sourceの信頼度(0-100)。source_priority=1が最も信頼できる。"""
    return MARKET_SOURCE_PRIORITY_SCORES.get(source_priority, MARKET_SOURCE_FALLBACK_SCORE)


def score_data_freshness(captured_at: datetime, now: datetime) -> Decimal:
    """データ鮮度の信頼度(0-100)。captured_atからの経過時間で判定する。"""
    age = now - captured_at
    if age <= FRESHNESS_WITHIN_24H:
        return FRESHNESS_SCORE_24H
    if age <= FRESHNESS_WITHIN_7D:
        return FRESHNESS_SCORE_7D
    if age <= FRESHNESS_WITHIN_30D:
        return FRESHNESS_SCORE_30D
    return FRESHNESS_SCORE_OLDER


def score_data_volume(data_count: int) -> Decimal:
    """データ件数の信頼度(0-100)。"""
    for threshold, score in VOLUME_THRESHOLDS:
        if data_count >= threshold:
            return score
    return VOLUME_SCORE_BELOW_MIN


def score_market_consensus(price_points: list[Decimal]) -> Decimal:
    """市場一致度の信頼度(0-100)。複数市場価格の乖離率から算出する（仮実装）。

    価格点が2件未満の場合は算出不能のため中立値(MARKET_CONSENSUS_DEFAULT_SCORE)を返す。
    """
    valid_points = [p for p in price_points if p > ZERO]
    if len(valid_points) < 2:
        return MARKET_CONSENSUS_DEFAULT_SCORE

    mean = sum(valid_points) / len(valid_points)
    if mean <= ZERO:
        return MARKET_CONSENSUS_DEFAULT_SCORE

    spread_percent = (max(valid_points) - min(valid_points)) / mean * HUNDRED
    score = HUNDRED - (spread_percent / MARKET_CONSENSUS_ZERO_SCORE_SPREAD_PERCENT) * HUNDRED
    return max(ZERO, min(HUNDRED, score))


def apply_weight(raw_score: Decimal, max_points: Decimal) -> Decimal:
    return _round_points((raw_score / HUNDRED) * max_points)
