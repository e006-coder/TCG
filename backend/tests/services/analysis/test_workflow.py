"""Application Layer(analysis)の統合テスト。

Card Identity Engine・Market Engineは実データをDBから検索するため、これらのテストは
実DB接続が必要（`docker compose up -d` 済み、`seed/seed_data.py` 投入済みが前提）。

market_pricesは追記専用でDELETEもDBトリガーで禁止されているため、テストデータを
committすると永久に残ってしまう。そのため各テストは一度もcommitせず、最後に
ROLLBACKすることでDBを一切変更せずに検証する（本ワークフローが呼び出す各Engineの
関数はいずれも内部でcommitしないものだけを使っている）。
"""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.core.database import SessionLocal
from app.models import Card, GameTitle, Marketplace, Series
from app.services.analysis.exceptions import CardNotResolvedError
from app.services.analysis.schemas import AnalysisRequest
from app.services.analysis.service import analyze
from app.services.decision.schemas import DecisionVerdict
from app.services.market import repository as market_repository


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def _make_card(db, *, code_suffix: str, card_number: str, name: str):
    game = GameTitle(
        name=f"AnalysisVerifyGame{code_suffix}", code=f"ANALYSISVERIFYGAME{code_suffix}"
    )
    db.add(game)
    db.flush()
    series = Series(game_id=game.game_id, name=f"AnalysisVerifySeries{code_suffix}")
    db.add(series)
    db.flush()
    card = Card(series_id=series.series_id, card_number=card_number, name=name)
    db.add(card)
    db.flush()
    return card


def _snkrdunk(db) -> Marketplace:
    marketplace = db.query(Marketplace).filter(Marketplace.code == "SNKRDUNK").first()
    assert marketplace is not None, "seed marketplaces missing; run seed/seed_data.py first"
    return marketplace


def test_buy_case(db):
    card = _make_card(db, code_suffix="B", card_number="AW-001", name="分析検証カードBUY")
    snkrdunk = _snkrdunk(db)
    market_repository.insert_price(
        db,
        card_id=card.card_id,
        marketplace_id=snkrdunk.marketplace_id,
        price=20000,
        listing_price=None,
        sold_price=20000,
        listing_count=5,
        sold_count=3,
        source_priority=1,
        captured_at=datetime.now(timezone.utc),
    )

    request = AnalysisRequest(
        query="分析検証カードBUY",
        purchase_price=Decimal("10000"),
        purchase_fee=Decimal("500"),
        shipping_cost=Decimal("200"),
        grading_fee=Decimal("1000"),
        sell_fee_rate=Decimal("0.10"),
        price_advantage_percent=Decimal("15"),
        liquidity_score=Decimal("80"),
        capital_lockup_days=5,
    )

    result = analyze(db, request)

    assert result.card.card_id == card.card_id
    assert result.price_result.total_investment == Decimal("11700")
    assert result.price_result.profit_amount == Decimal("6300")
    assert result.rule_result.approved is True
    assert result.decision_result.decision == DecisionVerdict.BUY
    assert result.decision_result.score >= Decimal("80")
    assert result.confidence_result.confidence_score > Decimal("0")
    assert "BUY" in result.explain_result.summary
    assert result.recommendation_result.rank == 1
    assert result.recommendation_result.decision == DecisionVerdict.BUY
    assert result.opportunity_results == []  # 30日平均等を指定していないため検知なし


def test_pass_case_from_rule_failure(db):
    card = _make_card(db, code_suffix="P", card_number="AW-002", name="分析検証カードPASS")
    snkrdunk = _snkrdunk(db)
    market_repository.insert_price(
        db,
        card_id=card.card_id,
        marketplace_id=snkrdunk.marketplace_id,
        price=11800,
        listing_price=None,
        sold_price=11800,
        listing_count=1,
        sold_count=1,
        source_priority=1,
        captured_at=datetime.now(timezone.utc),
    )

    request = AnalysisRequest(
        query="分析検証カードPASS",
        purchase_price=Decimal("10000"),
        purchase_fee=Decimal("500"),
        shipping_cost=Decimal("200"),
        grading_fee=Decimal("1000"),
        sell_fee_rate=Decimal("0"),
        price_advantage_percent=Decimal("0"),
        liquidity_score=Decimal("10"),
        capital_lockup_days=60,
    )

    result = analyze(db, request)

    assert result.price_result.profit_amount == Decimal("100")  # 11800 - 0 - 11700
    assert result.rule_result.approved is False
    assert "RULE_PROFIT_MIN" in result.rule_result.failed_rules
    assert result.decision_result.decision == DecisionVerdict.PASS
    assert result.decision_result.failed_rules == result.rule_result.failed_rules
    assert "PASS" in result.explain_result.summary
    assert result.recommendation_result.priority.value == "LOW"


def test_multiple_opportunities_case(db):
    card = _make_card(db, code_suffix="O", card_number="AW-003", name="分析検証カードOPP")
    snkrdunk = _snkrdunk(db)
    market_repository.insert_price(
        db,
        card_id=card.card_id,
        marketplace_id=snkrdunk.marketplace_id,
        price=80000,
        listing_price=None,
        sold_price=80000,
        listing_count=5,
        sold_count=2,
        source_priority=1,
        captured_at=datetime.now(timezone.utc),
    )

    request = AnalysisRequest(
        query="分析検証カードOPP",
        purchase_price=Decimal("10000"),
        purchase_fee=Decimal("500"),
        shipping_cost=Decimal("200"),
        grading_fee=Decimal("1000"),
        sell_fee_rate=Decimal("0.10"),
        price_advantage_percent=Decimal("15"),
        liquidity_score=Decimal("80"),
        capital_lockup_days=5,
        average_30d_price=Decimal("100000"),  # 現在80000円 <= 100000*80% -> PRICE_DROP
        listing_count_current=5,
        listing_count_previous=10,  # 50%減少 -> SUPPLY_DROP
    )

    result = analyze(db, request)

    detected_types = {o.opportunity_type for o in result.opportunity_results}
    assert detected_types == {"PRICE_DROP", "SUPPLY_DROP"}
    assert all(o.card_id == card.card_id for o in result.opportunity_results)


def test_card_not_resolved_raises():
    db = SessionLocal()
    try:
        request = AnalysisRequest(
            query="存在しないカード名xyz123",
            purchase_price=Decimal("1000"),
            capital_lockup_days=5,
        )
        with pytest.raises(CardNotResolvedError):
            analyze(db, request)
    finally:
        db.rollback()
        db.close()
