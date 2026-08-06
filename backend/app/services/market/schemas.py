from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class MarketPriceInput(BaseModel):
    """外部ソース（スクレイピング等）から取得した1マーケットプレイス分の価格観測。"""

    card_id: UUID
    marketplace_id: UUID
    price: int | None = None
    listing_price: int | None = None
    sold_price: int | None = None
    listing_count: int | None = None
    sold_count: int | None = None
    captured_at: datetime


class MarketSnapshot(BaseModel):
    """保存済み価格観測（market_pricesの1行に対応）。"""

    price_id: UUID
    card_id: UUID
    marketplace_id: UUID
    marketplace_code: str | None
    price: int | None
    listing_price: int | None
    sold_price: int | None
    listing_count: int | None
    sold_count: int | None
    source_priority: int
    captured_at: datetime

    model_config = {"from_attributes": True}
