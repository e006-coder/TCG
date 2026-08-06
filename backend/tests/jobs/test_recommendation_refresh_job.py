from decimal import Decimal
from unittest.mock import patch

import pytest

from app.jobs.exceptions import JobExecutionError
from app.jobs.recommendation_refresh_job import run
from app.models import Card, GameTitle, RecommendationResultLog, Series
from app.services.confidence.schemas import ConfidenceGrade, ConfidenceResult
from app.services.decision.schemas import DecisionResult, DecisionVerdict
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


def _candidate(
    card_id, *, decision: DecisionVerdict = DecisionVerdict.BUY
) -> RecommendationCandidate:
    return RecommendationCandidate(
        card_id=card_id,
        decision_result=DecisionResult(
            score=Decimal("85"), decision=decision, reasons=["good margin"], failed_rules=[]
        ),
        confidence_result=ConfidenceResult(
            confidence_score=Decimal("90"), grade=ConfidenceGrade.HIGH, factors=["市場一致度が高い"]
        ),
        inventory_info=InventoryInfo(existing_stock_quantity=0, capital_lockup_days=14),
    )


def test_recommendation_refresh_job_normal_execution(db):
    card = _make_card(db, code_suffix="R1", card_number="JOB-R-001", name="JobVerifyカードR1")

    candidates = [_candidate(card.card_id)]

    result = run(db, candidates)

    assert result.refreshed_count == 1
    assert result.results[0].card_id == card.card_id

    saved = (
        db.query(RecommendationResultLog)
        .filter(RecommendationResultLog.card_id == card.card_id)
        .all()
    )
    assert len(saved) == 1
    assert saved[0].analysis_id is None  # 単発Analysis Orchestrator実行に紐付かない定期更新
    assert saved[0].decision == DecisionVerdict.BUY.value


def test_recommendation_refresh_job_raises_on_engine_failure(db):
    card = _make_card(db, code_suffix="R2", card_number="JOB-R-002", name="JobVerifyカードR2")
    candidates = [_candidate(card.card_id)]

    with patch("app.jobs.recommendation_refresh_job.rank", side_effect=RuntimeError("boom")):
        with pytest.raises(JobExecutionError):
            run(db, candidates)

    remaining = (
        db.query(RecommendationResultLog)
        .filter(RecommendationResultLog.card_id == card.card_id)
        .count()
    )
    assert remaining == 0


def test_recommendation_refresh_job_rolls_back_entire_batch_on_save_failure(db):
    card1 = _make_card(db, code_suffix="R3", card_number="JOB-R-003", name="JobVerifyカードR3")
    card2 = _make_card(db, code_suffix="R4", card_number="JOB-R-004", name="JobVerifyカードR4")
    candidates = [_candidate(card1.card_id), _candidate(card2.card_id)]

    from app.api import repository as api_repository

    real_save = api_repository.save_recommendation_result

    # 1件目は正常に保存されるが、2件目でRepository層が失敗した状況を模擬する
    call_count = {"n": 0}

    def _flaky_save(db, analysis_id, result):
        call_count["n"] += 1
        if call_count["n"] == 2:
            raise RuntimeError("save failed")
        return real_save(db, analysis_id, result)

    with patch(
        "app.jobs.recommendation_refresh_job.api_repository.save_recommendation_result",
        side_effect=_flaky_save,
    ):
        with pytest.raises(JobExecutionError):
            run(db, candidates)

    remaining = (
        db.query(RecommendationResultLog)
        .filter(RecommendationResultLog.card_id == card1.card_id)
        .count()
    )
    assert remaining == 0
