"""Market Engine: 複数マーケットの価格データを統合する。

取得元優先順位（プログラムロジックで決定、AI判定は使用しない）:
  1. SNKRDUNK 成約価格
  2. SNKRDUNK 出品価格
  3. BIGWEB 販売価格
  4. 将来追加マーケット

価格はmarket_pricesへ必ずINSERTのみで記録する（DBトリガーによりUPDATE/DELETEは禁止）。
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.market import repository
from app.services.market.exceptions import MarketplaceNotFoundError
from app.services.market.schemas import MarketPriceInput, MarketSnapshot

PRIORITY_SNKRDUNK_SOLD = 1
PRIORITY_SNKRDUNK_LISTING = 2
PRIORITY_BIGWEB = 3
PRIORITY_FUTURE_MARKETPLACE = 4


def determine_source_priority(marketplace_code: str | None, has_sold_price: bool) -> int:
    """マーケットプレイスコードと成約価格の有無から取得元優先順位を決定する。"""
    code = (marketplace_code or "").upper()
    if code == "SNKRDUNK":
        return PRIORITY_SNKRDUNK_SOLD if has_sold_price else PRIORITY_SNKRDUNK_LISTING
    if code == "BIGWEB":
        return PRIORITY_BIGWEB
    return PRIORITY_FUTURE_MARKETPLACE


def _to_snapshot(row, marketplace_code: str | None) -> MarketSnapshot:
    return MarketSnapshot(
        price_id=row.price_id,
        card_id=row.card_id,
        marketplace_id=row.marketplace_id,
        marketplace_code=marketplace_code,
        price=row.price,
        listing_price=row.listing_price,
        sold_price=row.sold_price,
        listing_count=row.listing_count,
        sold_count=row.sold_count,
        source_priority=row.source_priority,
        captured_at=row.captured_at,
    )


def record_price(db: Session, data: MarketPriceInput) -> MarketSnapshot:
    marketplace = repository.get_marketplace(db, data.marketplace_id)
    if marketplace is None:
        raise MarketplaceNotFoundError(str(data.marketplace_id))

    priority = determine_source_priority(marketplace.code, data.sold_price is not None)

    row = repository.insert_price(
        db,
        card_id=data.card_id,
        marketplace_id=data.marketplace_id,
        price=data.price,
        listing_price=data.listing_price,
        sold_price=data.sold_price,
        listing_count=data.listing_count,
        sold_count=data.sold_count,
        source_priority=priority,
        captured_at=data.captured_at,
    )
    db.commit()
    db.refresh(row)
    return _to_snapshot(row, marketplace.code)


def get_best_price(db: Session, card_id: UUID) -> MarketSnapshot | None:
    """優先順位（SNKRDUNK成約 > SNKRDUNK出品 > BIGWEB > 将来マーケット）に基づく代表価格を返す。"""
    row = repository.get_best_price(db, card_id)
    if row is None:
        return None
    return _to_snapshot(row, row.marketplace.code)


def get_latest_by_marketplace(db: Session, card_id: UUID) -> list[MarketSnapshot]:
    rows = repository.get_latest_by_marketplace(db, card_id)
    return [_to_snapshot(r, r.marketplace.code) for r in rows]


def get_price_history(
    db: Session,
    card_id: UUID,
    since: datetime | None = None,
    marketplace_id: UUID | None = None,
) -> list[MarketSnapshot]:
    rows = repository.get_price_history(db, card_id, since=since, marketplace_id=marketplace_id)
    return [_to_snapshot(r, r.marketplace.code) for r in rows]
