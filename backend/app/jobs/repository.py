"""Job Layerの各Jobは、job_runsへのDB操作をこのRepository経由でのみ行う。

判断ロジック・計算は一切書かない。渡された値をそのままjob_runsへ書き込む/更新するだけ。
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy.orm import Session

from app.models import JobRun


class JobRunStatus(str, Enum):
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"


def create_job_run(db: Session, *, job_name: str, started_at: datetime) -> JobRun:
    row = JobRun(job_name=job_name, started_at=started_at, status=JobRunStatus.RUNNING.value)
    db.add(row)
    db.flush()
    return row


def finish_job_run(
    db: Session,
    job_run: JobRun,
    *,
    finished_at: datetime,
    status: JobRunStatus,
    processed_count: int,
    success_count: int,
    failure_count: int,
    error_message: str | None = None,
) -> JobRun:
    job_run.finished_at = finished_at
    job_run.status = status.value
    job_run.processed_count = processed_count
    job_run.success_count = success_count
    job_run.failure_count = failure_count
    job_run.error_message = error_message
    db.flush()
    return job_run
