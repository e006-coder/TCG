"""market_sync_job: Marketデータ更新処理を呼び出すJob。

Market Engine（app/services/market/）の内部には一切手を加えず、既存の
repository.py / service.py の関数をそのまま呼び出すだけ。取得元優先順位の
判定（determine_source_priority）もMarket Engine側の既存関数をそのまま使う
（Job内で新たに計算・判定ロジックを実装しない）。

1回のJob実行（run）はDBトランザクションとして原子的に扱う。1件でも失敗したら
それまでの変更を含めて全てROLLBACKし、JobExecutionErrorを送出する
（後でCelery/APSchedulerのタスクとして呼び出す場合も同じ振る舞いになる）。

実行結果はjob_runsへ記録する（app.jobs.repository経由）。job_run行自体は
バッチ本体とは別にcommitするため、バッチが失敗してROLLBACKされてもjob_runsの
記録（status=FAILURE、error_message）は残る。

手動実行:
    python -m app.jobs.market_sync_job --input path/to/items.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.jobs import repository as job_repository
from app.jobs.exceptions import JobExecutionError
from app.jobs.repository import JobRunStatus
from app.services.market import repository as market_repository
from app.services.market.exceptions import MarketplaceNotFoundError
from app.services.market.service import determine_source_priority

JOB_NAME = "market_sync_job"


class MarketSyncItem(BaseModel):
    """1件分の価格観測。実際の取得（スクレイピング等）はJobの外側で行い、
    その結果をこの形式でJobへ渡す想定（Jobは取得も計算もしない）。
    """

    card_id: UUID
    marketplace_id: UUID
    price: int | None = None
    listing_price: int | None = None
    sold_price: int | None = None
    listing_count: int | None = None
    sold_count: int | None = None
    captured_at: datetime


class MarketSyncJobResult(BaseModel):
    processed_count: int
    price_ids: list[UUID]


def run(db: Session, items: list[MarketSyncItem]) -> MarketSyncJobResult:
    job_run = job_repository.create_job_run(
        db, job_name=JOB_NAME, started_at=datetime.now(timezone.utc)
    )
    db.commit()

    price_ids: list[UUID] = []
    try:
        for item in items:
            marketplace = market_repository.get_marketplace(db, item.marketplace_id)
            if marketplace is None:
                raise MarketplaceNotFoundError(str(item.marketplace_id))

            priority = determine_source_priority(marketplace.code, item.sold_price is not None)
            row = market_repository.insert_price(
                db,
                card_id=item.card_id,
                marketplace_id=item.marketplace_id,
                price=item.price,
                listing_price=item.listing_price,
                sold_price=item.sold_price,
                listing_count=item.listing_count,
                sold_count=item.sold_count,
                source_priority=priority,
                captured_at=item.captured_at,
            )
            price_ids.append(row.price_id)

        db.commit()
    except Exception as e:
        db.rollback()
        job_repository.finish_job_run(
            db,
            job_run,
            finished_at=datetime.now(timezone.utc),
            status=JobRunStatus.FAILURE,
            processed_count=len(items),
            success_count=0,
            failure_count=len(items),
            error_message=str(e),
        )
        db.commit()
        raise JobExecutionError(f"market_sync_job failed: {e}") from e

    job_repository.finish_job_run(
        db,
        job_run,
        finished_at=datetime.now(timezone.utc),
        status=JobRunStatus.SUCCESS,
        processed_count=len(items),
        success_count=len(price_ids),
        failure_count=0,
    )
    db.commit()

    return MarketSyncJobResult(processed_count=len(price_ids), price_ids=price_ids)


def _load_items(path: str) -> list[MarketSyncItem]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return [MarketSyncItem.model_validate(row) for row in raw]


def main() -> int:
    parser = argparse.ArgumentParser(description="Market data sync job")
    parser.add_argument(
        "--input", required=True, help="Path to a JSON file (array of MarketSyncItem)"
    )
    args = parser.parse_args()

    items = _load_items(args.input)
    db = SessionLocal()
    try:
        result = run(db, items)
    except JobExecutionError as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(f"OK: processed {result.processed_count} price(s): {result.price_ids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
