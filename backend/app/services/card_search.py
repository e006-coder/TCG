"""カード検索（UI向け）。

内部の照合ロジックは持たず、必ず app.services.card_identity_engine を経由する。
検索結果の一覧表示用にCard ORMオブジェクトへ変換するだけの薄いラッパー。
"""

from sqlalchemy.orm import Session

from app.models import Card
from app.services.card_identity_engine import DEFAULT_SIMILARITY_THRESHOLD, resolve


def search_cards(
    db: Session,
    query: str,
    limit: int = 20,
    similarity_threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> list[Card]:
    """クエリ文字列でカードを検索し、一致度の高い順にCardを返す（Card Identity Engine経由）。"""
    result = resolve(db, query, similarity_threshold=similarity_threshold, max_candidates=limit)

    card_ids = [c.card_id for c in result.candidates]
    if not card_ids:
        return []

    cards = db.query(Card).filter(Card.card_id.in_(card_ids)).all()
    order = {card_id: i for i, card_id in enumerate(card_ids)}
    cards.sort(key=lambda c: order[c.card_id])
    return cards
