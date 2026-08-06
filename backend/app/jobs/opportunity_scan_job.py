"""opportunity_scan_job: Opportunity Engineを実行するJob。

Opportunity Engine（app/services/opportunity/）の内部には一切手を加えず、
既存の service.detect() をそのまま呼び出すだけ。検知結果は
app.api.repository（既存のAPI Layer用リポジトリ）経由でopportunity_alertsへ
保存する。analysis_id は特定のAnalysis Orchestrator実行に紐付かない定期スキャン
であることを表すため None のまま保存する（DB操作は必ずRepository経由）。

1回のJob実行（run）はDBトランザクションとして原子的に扱う。1件でも失敗したら
それまでの変更を含めて全てROLLBACKし、JobExecutionErrorを送出する。

実行結果はjob_runsへ記録する（app.jobs.repository経由）。job_run行自体は
バッチ本体とは別にcommitするため、バッチが失敗してROLLBACKされてもjob_runsの
記録（status=FAILURE、error_message）は残る。

手動実行:
    python -m app.jobs.opportunity_scan_job --input path/to/requests.json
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
from app.services.opportunity.schemas import OpportunityInput, OpportunityResult
from app.services.opportunity.service import detect

JOB_NAME = "opportunity_scan_job"


class OpportunityScanJobResult(BaseModel):
    scanned_count: int
    detected_count: int
    results: list[OpportunityResult]


def run(db: Session, requests: list[OpportunityInput]) -> OpportunityScanJobResult:
    job_run = job_repository.create_job_run(
        db, job_name=JOB_NAME, started_at=datetime.now(timezone.utc)
    )
    db.commit()

    all_results: list[OpportunityResult] = []
    try:
        for request in requests:
            results = detect(db, request)
            if results:
                api_repository.save_opportunity_results(db, analysis_id=None, results=results)
            all_results.extend(results)

        db.commit()
    except Exception as e:
        db.rollback()
        job_repository.finish_job_run(
            db,
            job_run,
            finished_at=datetime.now(timezone.utc),
            status=JobRunStatus.FAILURE,
            processed_count=len(requests),
            success_count=0,
            failure_count=len(requests),
            error_message=str(e),
        )
        db.commit()
        raise JobExecutionError(f"opportunity_scan_job failed: {e}") from e

    job_repository.finish_job_run(
        db,
        job_run,
        finished_at=datetime.now(timezone.utc),
        status=JobRunStatus.SUCCESS,
        processed_count=len(requests),
        success_count=len(requests),
        failure_count=0,
    )
    db.commit()

    return OpportunityScanJobResult(
        scanned_count=len(requests), detected_count=len(all_results), results=all_results
    )


def _load_requests(path: str) -> list[OpportunityInput]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return [OpportunityInput.model_validate(row) for row in raw]


def main() -> int:
    parser = argparse.ArgumentParser(description="Opportunity scan job")
    parser.add_argument(
        "--input", required=True, help="Path to a JSON file (array of OpportunityInput)"
    )
    args = parser.parse_args()

    requests = _load_requests(args.input)
    db = SessionLocal()
    try:
        result = run(db, requests)
    except JobExecutionError as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(f"OK: scanned {result.scanned_count}, detected {result.detected_count} opportunity(ies)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
