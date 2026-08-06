from decimal import Decimal
from unittest.mock import patch

import pytest

from app.jobs.exceptions import JobExecutionError
from app.jobs.opportunity_scan_job import run
from app.models import Card, GameTitle, OpportunityAlert, Series
from app.services.opportunity.schemas import MarketPriceInput, OpportunityInput
from app.services.opportunity.service import detect as _detect


def _make_card(db, *, code_suffix: str, card_number: str, name: str) -> Card:
    game = GameTitle(name=f"JobVerifyGame{code_suffix}", code=f"JOBVERIFYGAME{code_suffix}")
    db.add(game)
    db.flush()
    series = Series(game_id=game.game_id, name=f"JobVerifySeries{code_suffix}")
    db.add(series)
    db.flush()
    card = Card(series_id=series.series_id, card_number=card_number, name=name)
    db.add(card)
    db.flush()
    return card


def test_opportunity_scan_job_normal_execution(db):
    card = _make_card(db, code_suffix="O1", card_number="JOB-O-001", name="JobVerifyカードO1")

    requests = [
        OpportunityInput(
            card_id=card.card_id,
            market_price=MarketPriceInput(
                current_price=Decimal("80000"), average_30d_price=Decimal("100000")
            ),
        )
    ]

    result = run(db, requests)

    assert result.scanned_count == 1
    assert result.detected_count == 1
    assert result.results[0].opportunity_type == "PRICE_DROP"

    saved = db.query(OpportunityAlert).filter(OpportunityAlert.card_id == card.card_id).all()
    assert len(saved) == 1
    assert saved[0].analysis_id is None  # 単発Analysis Orchestrator実行に紐付かない定期スキャン
    assert saved[0].opportunity_type == "PRICE_DROP"


def test_opportunity_scan_job_no_detection_saves_nothing(db):
    card = _make_card(db, code_suffix="O2", card_number="JOB-O-002", name="JobVerifyカードO2")

    requests = [
        OpportunityInput(
            card_id=card.card_id,
            market_price=MarketPriceInput(current_price=Decimal("100000")),  # 異常なし
        )
    ]

    result = run(db, requests)

    assert result.detected_count == 0
    saved = db.query(OpportunityAlert).filter(OpportunityAlert.card_id == card.card_id).all()
    assert saved == []


def test_opportunity_scan_job_raises_and_rolls_back_on_failure(db):
    card1 = _make_card(db, code_suffix="O3", card_number="JOB-O-003", name="JobVerifyカードO3")
    card2 = _make_card(db, code_suffix="O4", card_number="JOB-O-004", name="JobVerifyカードO4")

    requests = [
        OpportunityInput(
            card_id=card1.card_id,
            market_price=MarketPriceInput(
                current_price=Decimal("80000"), average_30d_price=Decimal("100000")
            ),
        ),
        OpportunityInput(
            card_id=card2.card_id,
            market_price=MarketPriceInput(current_price=Decimal("50000")),
        ),
    ]

    # 2件目の処理中にOpportunity Engine内で予期しない例外が起きたケースを模擬する
    # detect() 自体は読み取り専用（DB書き込みはJob側のsave呼び出しのみ）なので事前呼び出しでOK
    first_call_result = _detect(db, requests[0])

    with patch(
        "app.jobs.opportunity_scan_job.detect",
        side_effect=[first_call_result, RuntimeError("boom")],
    ):
        with pytest.raises(JobExecutionError):
            run(db, requests)

    remaining = db.query(OpportunityAlert).filter(OpportunityAlert.card_id == card1.card_id).count()
    assert remaining == 0
