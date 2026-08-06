"""recommendation_refresh_job: Recommendation Engineを実行し、順位付け結果を更新するJob。

Recommendation Engine（app/services/recommendation/）の内部には一切手を加えず、
既存の service.rank() をそのまま呼び出すだけ。各候補の DecisionResult /
ConfidenceResult は事前に算出済みのものを渡す（Jobでは判定・計算を一切行わない）。
結果は app.api.repository（既存のAPI Layer用リポジトリ）経由でrecommendation_results
へ保存する。analysis_id は特定のAnalysis Orchestrator実行に紐付かないバッチ更新
であることを表すため None のまま保存する（DB操作は必ずRepository経由）。

1回のJob実行（run）はDBトランザクションとして原子的に扱う。1件でも失敗したら
それまでの変更を含めて全てROLLBACKし、JobExecutionErrorを送出する。

実行結果はjob_runsへ記録する（app.jobs.repository経由）。job_run行自体は
バッチ本体とは別にcommitするため、バッチが失敗してROLLBACKされてもjob_runsの
記録（status=FAILURE、error_message）は残る。

手動実行:
    python -m app.jobs.recommendation_refresh_job --input path/to/candidates.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api import repository as api_repository
from app.core.database import SessionLocal
from app.jobs import repository as job_repository
from app.jobs.exceptions import JobExecutionError
from app.jobs.repository import JobRunStatus
from app.services.recommendation.schemas import RecommendationCandidate, RecommendationResult
from app.services.recommendation.service import rank

JOB_NAME = "recommendation_refresh_job"


class RecommendationRefreshJobResult(BaseModel):
    refreshed_count: int
    results: list[RecommendationResult]


def run(db: Session, candidates: list[RecommendationCandidate]) -> RecommendationRefreshJobResult:
    job_run = job_repository.create_job_run(
        db, job_name=JOB_NAME, started_at=datetime.now(timezone.utc)
    )
    db.commit()

    try:
        results = rank(db, candidates)
        for result in results:
            api_repository.save_recommendation_result(db, analysis_id=None, result=result)

        db.commit()
    except Exception as e:
        db.rollback()
        job_repository.finish_job_run(
            db,
            job_run,
            finished_at=datetime.now(timezone.utc),
            status=JobRunStatus.FAILURE,
            processed_count=len(candidates),
            success_count=0,
            failure_count=len(candidates),
            error_message=str(e),
        )
        db.commit()
        raise JobExecutionError(f"recommendation_refresh_job failed: {e}") from e

    job_repository.finish_job_run(
        db,
        job_run,
        finished_at=datetime.now(timezone.utc),
        status=JobRunStatus.SUCCESS,
        processed_count=len(candidates),
        success_count=len(results),
        failure_count=0,
    )
    db.commit()

    return RecommendationRefreshJobResult(refreshed_count=len(results), results=results)


def _load_candidates(path: str) -> list[RecommendationCandidate]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return [RecommendationCandidate.model_validate(row) for row in raw]


def main() -> int:
    parser = argparse.ArgumentParser(description="Recommendation refresh job")
    parser.add_argument(
        "--input", required=True, help="Path to a JSON file (array of RecommendationCandidate)"
    )
    args = parser.parse_args()

    candidates = _load_candidates(args.input)
    db = SessionLocal()
    try:
        result = run(db, candidates)
    except JobExecutionError as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(f"OK: refreshed {result.refreshed_count} recommendation(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
