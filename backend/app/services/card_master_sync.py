"""CardMaster自動更新ロジック。

判定はすべてプログラムロジック（difflibによる決定的な文字列類似度計算）で行い、
AIによる判定は一切行わない。判定に使った類似度スコアや理由は保存し、後から
再現可能にする。
"""

from difflib import SequenceMatcher
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Card, CardUpdatePending
from app.schemas.card_master import CardSyncInput, CardSyncResult

NAME_SIMILARITY_THRESHOLD = 90.0

REASON_CANDIDATE_NOT_FOUND = "CANDIDATE_NOT_FOUND"
REASON_SERIES_MISMATCH = "SERIES_MISMATCH"
REASON_CARD_NUMBER_MISMATCH = "CARD_NUMBER_MISMATCH"
REASON_NAME_SIMILARITY_LOW = "NAME_SIMILARITY_LOW"


def name_similarity(a: str, b: str) -> float:
    """カード名の類似度を0-100で返す。"""
    return SequenceMatcher(None, a, b).ratio() * 100


def sync_card(
    db: Session, candidate_card_id: UUID | None, incoming: CardSyncInput
) -> CardSyncResult:
    """CardMaster自動更新の判定・実行。

    candidate_card_id は Card Identity Engine（app.services.card_identity_engine.resolve）
    で解決済みの card_id を渡すこと。生の文字列（カード名等）から直接この関数を
    呼び出さない。

    candidate_card_idで指定した既存カードに対し、
      - series_idが一致する
      - card_numberが一致する
      - カード名の類似度が90%以上
    を全て満たす場合のみ自動でUPDATEする。いずれかを満たさない場合は更新せず、
    card_update_pendings に保留として保存する。
    """
    candidate: Card | None = db.get(Card, candidate_card_id) if candidate_card_id else None

    reasons: list[str] = []
    similarity: float | None = None

    if candidate is None:
        reasons.append(REASON_CANDIDATE_NOT_FOUND)
    else:
        if incoming.series_id != candidate.series_id:
            reasons.append(REASON_SERIES_MISMATCH)
        if incoming.card_number != candidate.card_number:
            reasons.append(REASON_CARD_NUMBER_MISMATCH)
        similarity = name_similarity(incoming.name, candidate.name)
        if similarity < NAME_SIMILARITY_THRESHOLD:
            reasons.append(REASON_NAME_SIMILARITY_LOW)

    if reasons:
        pending = CardUpdatePending(
            candidate_card_id=candidate.card_id if candidate else None,
            series_id=incoming.series_id,
            card_number=incoming.card_number,
            name=incoming.name,
            rarity=incoming.rarity,
            language=incoming.language,
            release_date=incoming.release_date,
            is_promo=incoming.is_promo,
            is_alt_art=incoming.is_alt_art,
            is_active=incoming.is_active,
            source_provider=incoming.source_provider,
            reasons=reasons,
            name_similarity=similarity,
            raw_payload=incoming.raw_payload,
        )
        db.add(pending)
        db.commit()
        db.refresh(pending)
        return CardSyncResult(
            updated=False,
            pending_id=pending.pending_id,
            reasons=reasons,
            name_similarity=similarity,
        )

    candidate.name = incoming.name
    candidate.rarity = incoming.rarity
    candidate.language = incoming.language
    candidate.release_date = incoming.release_date
    candidate.is_promo = incoming.is_promo
    candidate.is_alt_art = incoming.is_alt_art
    candidate.is_active = incoming.is_active
    db.commit()

    return CardSyncResult(
        updated=True,
        card_id=candidate.card_id,
        reasons=[],
        name_similarity=similarity,
    )
