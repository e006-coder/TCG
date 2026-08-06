"""job_runsへの記録が、各Jobのバッチ本体のROLLBACKとは独立して残ることを検証する。

Job本体（market_prices等の書き込み）は失敗時にROLLBACKされるが、job_runsは
create_job_run()時点で先にcommitし、finish_job_run()も失敗パスで別途commitして
いるため、失敗ケースでもjob_runs行自体は残る（status=FAILURE/error_message付き）。
"""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.jobs.exceptions import JobExecutionError
from app.jobs.market_sync_job import MarketSyncItem
from app.jobs.market_sync_job import run as run_market_sync
from app.jobs.opportunity_scan_job import run as run_opportunity_scan
from app.jobs.recommendation_refresh_job import run as run_recommendation_refresh
from app.jobs.repository import JobRunStatus
from app.models import Card, GameTitle, JobRun, MarketPrice, Series
from app.services.confidence.schemas import ConfidenceGrade, ConfidenceResult
from app.services.decision.schemas import DecisionResult, DecisionVerdict
from app.services.opportunity.schemas import MarketPriceInput, OpportunityInput
from app.services.recommendation.schemas import InventoryInfo, RecommendationCandidate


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


def _snkrdunk(db):
    from app.models import Marketplace

    marketplace = db.query(Marketplace).filter(Marketplace.code == "SNKRDUNK").first()
    assert marketplace is not None, "seed marketplaces missing; run seed/seed_data.py first"
    return marketplace


def test_market_sync_job_records_success_job_run(db):
    card = _make_card(db, code_suffix="JR1", card_number="JOB-JR-001", name="JobVerifyカードJR1")
    snkrdunk = _snkrdunk(db)

    items = [
        MarketSyncItem(
            card_id=card.card_id,
            marketplace_id=snkrdunk.marketplace_id,
            price=1000,
            sold_price=1000,
            captured_at=datetime.now(timezone.utc),
        )
    ]

    run_market_sync(db, items)

    job_runs = db.query(JobRun).filter(JobRun.job_name == "market_sync_job").all()
    assert len(job_runs) == 1
    job_run = job_runs[0]
    assert job_run.status == JobRunStatus.SUCCESS.value
    assert job_run.finished_at is not None
    assert job_run.processed_count == 1
    assert job_run.success_count == 1
    assert job_run.failure_count == 0
    assert job_run.error_message is None


def test_market_sync_job_records_failure_job_run_even_though_batch_rolls_back(db):
    card = _make_card(db, code_suffix="JR2", card_number="JOB-JR-002", name="JobVerifyカードJR2")

    items = [
        MarketSyncItem(
            card_id=card.card_id,
            marketplace_id=uuid4(),  # 存在しないmarketplace_id
            price=1000,
            captured_at=datetime.now(timezone.utc),
        )
    ]

    with pytest.raises(JobExecutionError):
        run_market_sync(db, items)

    # バッチ本体（market_prices）はROLLBACKされて残らない
    assert db.query(MarketPrice).filter(MarketPrice.card_id == card.card_id).count() == 0

    # job_runsの記録自体はROLLBACKに巻き込まれず残る
    job_runs = db.query(JobRun).filter(JobRun.job_name == "market_sync_job").all()
    assert len(job_runs) == 1
    job_run = job_runs[0]
    assert job_run.status == JobRunStatus.FAILURE.value
    assert job_run.finished_at is not None
    assert job_run.processed_count == 1
    assert job_run.success_count == 0
    assert job_run.failure_count == 1
    assert job_run.error_message is not None


def test_opportunity_scan_job_records_job_run(db):
    card = _make_card(db, code_suffix="JR3", card_number="JOB-JR-003", name="JobVerifyカードJR3")

    requests = [
        OpportunityInput(
            card_id=card.card_id,
            market_price=MarketPriceInput(
                current_price=Decimal("80000"), average_30d_price=Decimal("100000")
            ),
        )
    ]

    run_opportunity_scan(db, requests)

    job_runs = db.query(JobRun).filter(JobRun.job_name == "opportunity_scan_job").all()
    assert len(job_runs) == 1
    assert job_runs[0].status == JobRunStatus.SUCCESS.value
    assert job_runs[0].processed_count == 1
    assert job_runs[0].success_count == 1
    assert job_runs[0].failure_count == 0


def test_recommendation_refresh_job_records_job_run(db):
    card = _make_card(db, code_suffix="JR4", card_number="JOB-JR-004", name="JobVerifyカードJR4")

    candidates = [
        RecommendationCandidate(
            card_id=card.card_id,
            decision_result=DecisionResult(
                score=Decimal("85"),
                decision=DecisionVerdict.BUY,
                reasons=["good margin"],
                failed_rules=[],
            ),
            confidence_result=ConfidenceResult(
                confidence_score=Decimal("90"),
                grade=ConfidenceGrade.HIGH,
                factors=["市場一致度が高い"],
            ),
            inventory_info=InventoryInfo(existing_stock_quantity=0, capital_lockup_days=14),
        )
    ]

    run_recommendation_refresh(db, candidates)

    job_runs = db.query(JobRun).filter(JobRun.job_name == "recommendation_refresh_job").all()
    assert len(job_runs) == 1
    assert job_runs[0].status == JobRunStatus.SUCCESS.value
    assert job_runs[0].processed_count == 1
    assert job_runs[0].success_count == 1
    assert job_runs[0].failure_count == 0
