from enum import Enum
from uuid import UUID

from pydantic import BaseModel


class CardIdentityStatus(str, Enum):
    RESOLVED = "RESOLVED"
    AMBIGUOUS = "AMBIGUOUS"
    NOT_FOUND = "NOT_FOUND"


class CardIdentityCandidate(BaseModel):
    card_id: UUID
    score: float
    matched_source: str


class CardIdentityResult(BaseModel):
    """Card Identity Engineの解決結果。

    RESOLVED時のみ card_id が確定する。以降の処理（画面・API・AI）は
    この card_id のみを用い、入力文字列を後段に引き回さないこと。
    """

    status: CardIdentityStatus
    query: str
    card_id: UUID | None = None
    candidates: list[CardIdentityCandidate] = []
