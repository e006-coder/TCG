from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.services.confidence import scorer


def test_score_market_source_known_priorities():
    assert scorer.score_market_source(1) == Decimal("100")
    assert scorer.score_market_source(2) == Decimal("80")
    assert scorer.score_market_source(3) == Decimal("60")
    assert scorer.score_market_source(4) == Decimal("40")


def test_score_market_source_unknown_priority_falls_back_to_lowest_tier():
    assert scorer.score_market_source(99) == Decimal("40")


def test_score_data_freshness_boundaries():
    now = datetime(2026, 8, 6, 12, 0, 0, tzinfo=timezone.utc)
    assert scorer.score_data_freshness(now - timedelta(hours=1), now) == Decimal("100")
    assert scorer.score_data_freshness(now - timedelta(days=3), now) == Decimal("80")
    assert scorer.score_data_freshness(now - timedelta(days=20), now) == Decimal("50")
    assert scorer.score_data_freshness(now - timedelta(days=90), now) == Decimal("30")


def test_score_data_volume_thresholds():
    assert scorer.score_data_volume(150) == Decimal("100")
    assert scorer.score_data_volume(100) == Decimal("100")
    assert scorer.score_data_volume(60) == Decimal("80")
    assert scorer.score_data_volume(15) == Decimal("60")
    assert scorer.score_data_volume(1) == Decimal("40")
    assert scorer.score_data_volume(0) == Decimal("0")


def test_score_market_consensus_insufficient_data_returns_neutral_default():
    assert scorer.score_market_consensus([]) == Decimal("70")
    assert scorer.score_market_consensus([Decimal("1000")]) == Decimal("70")


def test_score_market_consensus_tight_spread_scores_high():
    score = scorer.score_market_consensus([Decimal("1000"), Decimal("1010"), Decimal("990")])
    assert score > Decimal("90")


def test_score_market_consensus_wide_spread_scores_low():
    score = scorer.score_market_consensus([Decimal("1000"), Decimal("2000")])
    assert score < Decimal("30")


def test_apply_weight_scales_raw_score_to_max_points():
    assert scorer.apply_weight(Decimal("100"), Decimal("30")) == Decimal("30.00")
    assert scorer.apply_weight(Decimal("70"), Decimal("20")) == Decimal("14.00")
    assert scorer.apply_weight(Decimal("0"), Decimal("30")) == Decimal("0.00")
