from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.jobs.exceptions import JobExecutionError
from app.jobs.market_sync_job import MarketSyncItem, run
from app.models import Card, GameTitle, Marketplace, MarketPrice, Series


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


def _snkrdunk(db) -> Marketplace:
    marketplace = db.query(Marketplace).filter(Marketplace.code == "SNKRDUNK").first()
    assert marketplace is not None, "seed marketplaces missing; run seed/seed_data.py first"
    return marketplace


def test_market_sync_job_normal_execution(db):
    card = _make_card(db, code_suffix="M1", card_number="JOB-M-001", name="JobVerifyカードM1")
    snkrdunk = _snkrdunk(db)

    items = [
        MarketSyncItem(
            card_id=card.card_id,
            marketplace_id=snkrdunk.marketplace_id,
            price=20000,
            sold_price=20000,
            listing_count=5,
            sold_count=3,
            captured_at=datetime.now(timezone.utc),
        )
    ]

    result = run(db, items)

    assert result.processed_count == 1
    assert len(result.price_ids) == 1

    saved = db.get(MarketPrice, result.price_ids[0])
    assert saved is not None
    assert saved.card_id == card.card_id
    assert saved.source_priority == 1  # SNKRDUNK + sold_price あり


def test_market_sync_job_raises_on_unknown_marketplace(db):
    card = _make_card(db, code_suffix="M2", card_number="JOB-M-002", name="JobVerifyカードM2")

    items = [
        MarketSyncItem(
            card_id=card.card_id,
            marketplace_id=uuid4(),  # 存在しないmarketplace_id
            price=1000,
            captured_at=datetime.now(timezone.utc),
        )
    ]

    with pytest.raises(JobExecutionError):
        run(db, items)


def test_market_sync_job_rolls_back_entire_batch_on_failure(db):
    """バッチ内の1件が失敗したら、成功していた分も含めて全てROLLBACKされる。"""
    card1 = _make_card(db, code_suffix="M3", card_number="JOB-M-003", name="JobVerifyカードM3")
    card2 = _make_card(db, code_suffix="M4", card_number="JOB-M-004", name="JobVerifyカードM4")
    snkrdunk = _snkrdunk(db)

    items = [
        MarketSyncItem(
            card_id=card1.card_id,
            marketplace_id=snkrdunk.marketplace_id,
            price=15000,
            sold_price=15000,
            captured_at=datetime.now(timezone.utc),
        ),
        MarketSyncItem(
            card_id=card2.card_id,
            marketplace_id=uuid4(),  # 2件目で失敗させる
            price=16000,
            captured_at=datetime.now(timezone.utc),
        ),
    ]

    with pytest.raises(JobExecutionError):
        run(db, items)

    # 1件目分もCOMMITされていないことを確認する
    remaining = db.query(MarketPrice).filter(MarketPrice.card_id == card1.card_id).count()
    assert remaining == 0
