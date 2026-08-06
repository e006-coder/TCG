from datetime import datetime, timezone
from decimal import Decimal

from app.models import (
    AnalysisRun,
    Card,
    GameTitle,
    Marketplace,
    OpportunityAlert,
    RecommendationResultLog,
    Series,
)
from app.services.market import repository as market_repository


def _make_card(db, *, code_suffix: str, card_number: str, name: str) -> Card:
    game = GameTitle(name=f"ApiVerifyGame{code_suffix}", code=f"APIVERIFYGAME{code_suffix}")
    db.add(game)
    db.flush()
    series = Series(game_id=game.game_id, name=f"ApiVerifySeries{code_suffix}")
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


def _insert_price(db, card_id, marketplace_id, price):
    market_repository.insert_price(
        db,
        card_id=card_id,
        marketplace_id=marketplace_id,
        price=price,
        listing_price=None,
        sold_price=price,
        listing_count=5,
        sold_count=3,
        source_priority=1,
        captured_at=datetime.now(timezone.utc),
    )


def test_post_analysis_buy_case(client, db):
    card = _make_card(db, code_suffix="B", card_number="API-001", name="API検証カードBUY")
    snkrdunk = _snkrdunk(db)
    _insert_price(db, card.card_id, snkrdunk.marketplace_id, 20000)

    response = client.post(
        "/api/v1/analysis",
        json={
            "query": "API検証カードBUY",
            "purchase_price": "10000",
            "purchase_fee": "500",
            "shipping_cost": "200",
            "grading_fee": "1000",
            "sell_fee_rate": "0.10",
            "price_advantage_percent": "15",
            "liquidity_score": "80",
            "capital_lockup_days": 5,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision_result"]["decision"] == "BUY"
    assert Decimal(body["price_result"]["profit_amount"]) == Decimal("6300")
    assert body["rule_result"]["approved"] is True
    assert body["card"]["card_id"] == str(card.card_id)


def test_post_analysis_pass_case(client, db):
    card = _make_card(db, code_suffix="P", card_number="API-002", name="API検証カードPASS")
    snkrdunk = _snkrdunk(db)
    _insert_price(db, card.card_id, snkrdunk.marketplace_id, 11800)

    response = client.post(
        "/api/v1/analysis",
        json={
            "query": "API検証カードPASS",
            "purchase_price": "10000",
            "purchase_fee": "500",
            "shipping_cost": "200",
            "grading_fee": "1000",
            "sell_fee_rate": "0",
            "capital_lockup_days": 60,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision_result"]["decision"] == "PASS"
    assert body["rule_result"]["approved"] is False
    assert "RULE_PROFIT_MIN" in body["rule_result"]["failed_rules"]


def test_post_analysis_card_not_resolved_returns_404(client, db):
    response = client.post(
        "/api/v1/analysis",
        json={
            "query": "存在しないカード名xyz999",
            "purchase_price": "1000",
            "capital_lockup_days": 5,
        },
    )

    assert response.status_code == 404
    assert "detail" in response.json()


def test_post_analysis_response_shape(client, db):
    """AnalysisResultの全フィールドがレスポンスに含まれることを確認する。"""
    card = _make_card(db, code_suffix="S", card_number="API-003", name="API検証カードSHAPE")
    snkrdunk = _snkrdunk(db)
    _insert_price(db, card.card_id, snkrdunk.marketplace_id, 20000)

    response = client.post(
        "/api/v1/analysis",
        json={
            "query": "API検証カードSHAPE",
            "purchase_price": "10000",
            "purchase_fee": "500",
            "shipping_cost": "200",
            "grading_fee": "1000",
            "sell_fee_rate": "0.10",
            "price_advantage_percent": "15",
            "liquidity_score": "80",
            "capital_lockup_days": 5,
        },
    )

    assert response.status_code == 200
    body = response.json()
    for field in (
        "card",
        "price_result",
        "rule_result",
        "confidence_result",
        "decision_result",
        "explain_result",
        "recommendation_result",
        "opportunity_results",
    ):
        assert field in body, f"missing field: {field}"

    assert set(body["card"].keys()) >= {"card_id", "name", "card_number", "series_id"}
    assert isinstance(body["opportunity_results"], list)


def test_recommendations_and_opportunities_are_persisted_and_readable(client, db):
    card = _make_card(db, code_suffix="R", card_number="API-004", name="API検証カードREAD")
    snkrdunk = _snkrdunk(db)
    _insert_price(db, card.card_id, snkrdunk.marketplace_id, 80000)

    analysis_response = client.post(
        "/api/v1/analysis",
        json={
            "query": "API検証カードREAD",
            "purchase_price": "10000",
            "purchase_fee": "500",
            "shipping_cost": "200",
            "grading_fee": "1000",
            "sell_fee_rate": "0.10",
            "price_advantage_percent": "15",
            "liquidity_score": "80",
            "capital_lockup_days": 5,
            "average_30d_price": "100000",
            "listing_count_current": 5,
            "listing_count_previous": 10,
        },
    )
    assert analysis_response.status_code == 200

    rec_response = client.get(f"/api/v1/recommendations?card_id={card.card_id}")
    assert rec_response.status_code == 200
    rec_items = rec_response.json()["items"]
    assert len(rec_items) == 1
    assert rec_items[0]["card_id"] == str(card.card_id)

    opp_response = client.get(f"/api/v1/opportunities?card_id={card.card_id}")
    assert opp_response.status_code == 200
    opp_items = opp_response.json()["items"]
    detected_types = {item["opportunity_type"] for item in opp_items}
    assert detected_types == {"PRICE_DROP", "SUPPLY_DROP"}


def test_analysis_run_is_saved_and_linked_to_recommendation_and_opportunity(client, db):
    """analysis_runsに監査用の履歴が保存され、recommendation_results / opportunity_alerts
    がそのanalysis_idで正しく紐付いていることを確認する。
    """
    card = _make_card(db, code_suffix="H", card_number="API-005", name="API検証カードHISTORY")
    snkrdunk = _snkrdunk(db)
    _insert_price(db, card.card_id, snkrdunk.marketplace_id, 20000)

    response = client.post(
        "/api/v1/analysis",
        json={
            "query": "API検証カードHISTORY",
            "purchase_price": "10000",
            "purchase_fee": "500",
            "shipping_cost": "200",
            "grading_fee": "1000",
            "sell_fee_rate": "0.10",
            "price_advantage_percent": "15",
            "liquidity_score": "80",
            "capital_lockup_days": 5,
        },
    )
    assert response.status_code == 200
    body = response.json()

    run = db.query(AnalysisRun).filter(AnalysisRun.card_id == card.card_id).one()
    assert run.decision == body["decision_result"]["decision"] == "BUY"
    assert Decimal(run.score) == Decimal(body["decision_result"]["score"])
    assert Decimal(run.confidence_score) == Decimal(body["confidence_result"]["confidence_score"])
    assert run.executed_at is not None

    rec_row = (
        db.query(RecommendationResultLog)
        .filter(RecommendationResultLog.card_id == card.card_id)
        .one()
    )
    assert rec_row.analysis_id == run.analysis_id

    # このシナリオではOpportunityは検知されない想定（30日平均等を指定していないため）
    opp_rows = db.query(OpportunityAlert).filter(OpportunityAlert.card_id == card.card_id).all()
    assert all(row.analysis_id == run.analysis_id for row in opp_rows)


def test_openapi_schema_includes_new_endpoints(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/analysis" in paths
    assert "post" in paths["/api/v1/analysis"]
    assert "/api/v1/recommendations" in paths
    assert "get" in paths["/api/v1/recommendations"]
    assert "/api/v1/opportunities" in paths
    assert "get" in paths["/api/v1/opportunities"]


def test_docs_page_is_served(client):
    response = client.get("/docs")
    assert response.status_code == 200
