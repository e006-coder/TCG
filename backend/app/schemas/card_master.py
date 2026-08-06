from datetime import date
from uuid import UUID

from pydantic import BaseModel


class CardSyncInput(BaseModel):
    """外部ソース（スクレイピング等）から取得したカード情報。CardMaster自動更新の入力。"""

    series_id: UUID | None = None
    card_number: str
    name: str
    rarity: str | None = None
    language: str = "ja"
    release_date: date | None = None
    is_promo: bool = False
    is_alt_art: bool = False
    is_active: bool = True
    source_provider: str | None = None
    raw_payload: dict | None = None


class CardSyncResult(BaseModel):
    updated: bool
    card_id: UUID | None = None
    pending_id: UUID | None = None
    reasons: list[str] = []
    name_similarity: float | None = None
