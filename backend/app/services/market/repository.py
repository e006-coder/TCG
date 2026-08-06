"""Market Engineの永続化層。market_pricesはINSERT専用（DBトリガーでUPDATE/DELETE禁止）。"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Marketplace, MarketPrice


def get_marketplace(db: Session, marketplace_id: UUID) -> Marketplace | None:
    return db.get(Marketplace, marketplace_id)


def insert_price(
    db: Session,
    *,
    card_id: UUID,
    marketplace_id: UUID,
    price: int | None,
    listing_price: int | None,
    sold_price: int | None,
    listing_count: int | None,
    sold_count: int | None,
    source_priority: int,
    captured_at: datetime,
) -> MarketPrice:
    row = MarketPrice(
        card_id=card_id,
        marketplace_id=marketplace_id,
        price=price,
        listing_price=listing_price,
        sold_price=sold_price,
        listing_count=listing_count,
        sold_count=sold_count,
        source_priority=source_priority,
        captured_at=captured_at,
    )
    db.add(row)
    db.flush()
    return row


def get_best_price(db: Session, card_id: UUID) -> MarketPrice | None:
    """優先順位が最も高く（数値が小さく）、その中で最新の1件を返す。"""
    stmt = (
        select(MarketPrice)
        .where(MarketPrice.card_id == card_id)
        .order_by(MarketPrice.source_priority.asc(), MarketPrice.captured_at.desc())
        .limit(1)
    )
    return db.execute(stmt).scalars().first()


def get_latest_by_marketplace(db: Session, card_id: UUID) -> list[MarketPrice]:
    """マーケットプレイスごとに最新1件ずつ返す。"""
    stmt = (
        select(MarketPrice)
        .where(MarketPrice.card_id == card_id)
        .order_by(MarketPrice.marketplace_id, MarketPrice.captured_at.desc())
    )
    rows = db.execute(stmt).scalars().all()

    latest_by_marketplace: dict[UUID, MarketPrice] = {}
    for row in rows:
        if row.marketplace_id not in latest_by_marketplace:
            latest_by_marketplace[row.marketplace_id] = row
    return list(latest_by_marketplace.values())


def get_price_history(
    db: Session,
    card_id: UUID,
    since: datetime | None = None,
    marketplace_id: UUID | None = None,
) -> list[MarketPrice]:
    stmt = select(MarketPrice).where(MarketPrice.card_id == card_id)
    if since is not None:
        stmt = stmt.where(MarketPrice.captured_at >= since)
    if marketplace_id is not None:
        stmt = stmt.where(MarketPrice.marketplace_id == marketplace_id)
    stmt = stmt.order_by(MarketPrice.captured_at.asc())
    return list(db.execute(stmt).scalars().all())
