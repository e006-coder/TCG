"""市場異常検知の純粋関数群。DBアクセス・価格計算（Price Engine相当の計算）・利益計算・
Rule判定・Decision変更・BUY判断は一切行わない。すでに得られている市場価格情報から
「閾値を超えているかどうか」を判定するだけ。
"""

from decimal import ROUND_HALF_UP, Decimal

from app.services.opportunity.schemas import MarketPriceInput

ZERO = Decimal("0")
HUNDRED = Decimal("100")
SCORE_QUANTIZE = Decimal("0.01")


def _round_score(value: Decimal) -> Decimal:
    return value.quantize(SCORE_QUANTIZE, rounding=ROUND_HALF_UP)


def detect_price_drop(
    market_price: MarketPriceInput, threshold_percent: Decimal
) -> tuple[bool, Decimal, list[str]]:
    """現在価格 <= 30日平均価格 × threshold_percent% で検知する。"""
    average = market_price.average_30d_price
    if average is None or average <= ZERO:
        return False, ZERO, []

    ratio_percent = (market_price.current_price / average) * HUNDRED
    triggered = ratio_percent <= threshold_percent
    score = _round_score(max(ZERO, HUNDRED - ratio_percent))
    reasons = [
        f"現在価格{market_price.current_price}円は30日平均{average}円の{_round_score(ratio_percent)}%"
        f"（閾値{threshold_percent}%以下）"
    ]
    return triggered, score, reasons


def detect_price_spike(
    market_price: MarketPriceInput, threshold_percent: Decimal
) -> tuple[bool, Decimal, list[str]]:
    """7日間の価格変化率 >= threshold_percent% で検知する。"""
    price_7d_ago = market_price.price_7d_ago
    if price_7d_ago is None or price_7d_ago <= ZERO:
        return False, ZERO, []

    change_percent = (market_price.current_price - price_7d_ago) / price_7d_ago * HUNDRED
    triggered = change_percent >= threshold_percent
    score = _round_score(max(ZERO, change_percent))
    reasons = [
        f"7日前{price_7d_ago}円 → 現在{market_price.current_price}円（変化率{_round_score(change_percent)}%、"
        f"閾値{threshold_percent}%以上）"
    ]
    return triggered, score, reasons


def detect_market_gap(
    market_price: MarketPriceInput, threshold_percent: Decimal
) -> tuple[bool, Decimal, list[str]]:
    """複数マーケット間の価格差 >= threshold_percent% で検知する。"""
    prices = [p for p in market_price.market_prices if p > ZERO]
    if len(prices) < 2:
        return False, ZERO, []

    mean = sum(prices) / len(prices)
    if mean <= ZERO:
        return False, ZERO, []

    spread_percent = (max(prices) - min(prices)) / mean * HUNDRED
    triggered = spread_percent >= threshold_percent
    score = _round_score(max(ZERO, spread_percent))
    reasons = [
        f"市場間価格差{_round_score(spread_percent)}%（最安{min(prices)}円 ～ 最高{max(prices)}円、"
        f"閾値{threshold_percent}%以上）"
    ]
    return triggered, score, reasons


def detect_supply_drop(
    market_price: MarketPriceInput, threshold_percent: Decimal
) -> tuple[bool, Decimal, list[str]]:
    """出品数がthreshold_percent%以上減少した場合に検知する。"""
    current = market_price.listing_count_current
    previous = market_price.listing_count_previous
    if current is None or previous is None or previous <= 0:
        return False, ZERO, []

    drop_percent = (Decimal(previous - current) / Decimal(previous)) * HUNDRED
    triggered = drop_percent >= threshold_percent
    score = _round_score(max(ZERO, drop_percent))
    reasons = [
        f"出品数{previous}件 → {current}件（減少率{_round_score(drop_percent)}%、閾値{threshold_percent}%以上）"
    ]
    return triggered, score, reasons
