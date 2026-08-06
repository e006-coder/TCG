"""Card Identity Engine.

入力文字列（検索クエリ・OCR結果・外部データの型番等）を card_id へ変換する唯一の窓口。
画面・API・AIはすべてこのエンジンを経由して card_id を取得し、以降は card_id のみで
処理すること。生の文字列を後段（判定ロジックや別サービス呼び出し）に持ち回さない。

照合元は以下の7項目（4テーブル）。
  - CardMaster (cards.name)         … カード名
  - 型番        (cards.card_number)
  - Series      (series.name)
  - CardAlias   (card_aliases.alias_text)
      alias_type で 略称(abbreviation) / 英語名(en) / ひらがな(hiragana) /
      カタカナ(katakana) / OCR候補(ocr) を区別する。

判定は pg_trgm（あいまい一致）と Full Text Search（tsvector, 単語単位一致）による
決定的なスコア計算のみで行う。AIによる判定は行わない。
"""

from uuid import UUID

from sqlalchemy import case, func, literal, or_, select, text
from sqlalchemy.orm import Session

from app.models import Card, CardAlias, Series
from app.schemas.card_identity import CardIdentityCandidate, CardIdentityResult, CardIdentityStatus

DEFAULT_SIMILARITY_THRESHOLD = 0.2
AUTO_RESOLVE_SCORE = 90.0
AMBIGUOUS_MARGIN = 5.0
MAX_CANDIDATES = 5

SOURCE_CARD_MASTER_NAME = "CARD_MASTER_NAME"
SOURCE_CARD_NUMBER = "CARD_NUMBER"
SOURCE_SERIES = "SERIES"


def _match_rows(
    db: Session, term: str, similarity_threshold: float
) -> list[tuple[UUID, float, str]]:
    # PostgreSQLのSETはプリペアドステートメントのパラメータを受け付けないため、
    # アプリ内部の数値（ユーザー入力ではない）をリテラルとして埋め込む。
    threshold = float(similarity_threshold)
    db.execute(text(f"SET LOCAL pg_trgm.similarity_threshold = {threshold}"))

    tsquery = func.websearch_to_tsquery("simple", term)

    def score_expr(column, fts_condition):
        # similarity()は0-1、Full Text Searchの一致は語単位のためsimilarity()が低く
        # 出ることがある。FTS側が一致していればその分を保証スコアとして加味する。
        return func.greatest(
            func.similarity(column, term) * 100,
            case((fts_condition, 90.0), else_=0.0),
        )

    name_matches = select(
        Card.card_id.label("card_id"),
        score_expr(Card.name, Card.search_vector.op("@@")(tsquery)).label("score"),
        literal(SOURCE_CARD_MASTER_NAME).label("source"),
    ).where(or_(Card.name.op("%")(term), Card.search_vector.op("@@")(tsquery)))

    number_matches = select(
        Card.card_id.label("card_id"),
        (func.similarity(Card.card_number, term) * 100).label("score"),
        literal(SOURCE_CARD_NUMBER).label("source"),
    ).where(Card.card_number.op("%")(term))

    alias_matches = select(
        CardAlias.card_id.label("card_id"),
        score_expr(CardAlias.alias_text, CardAlias.search_vector.op("@@")(tsquery)).label("score"),
        func.concat("CARD_ALIAS:", func.coalesce(CardAlias.alias_type, "unknown")).label("source"),
    ).where(or_(CardAlias.alias_text.op("%")(term), CardAlias.search_vector.op("@@")(tsquery)))

    series_matches = (
        select(
            Card.card_id.label("card_id"),
            score_expr(Series.name, Series.search_vector.op("@@")(tsquery)).label("score"),
            literal(SOURCE_SERIES).label("source"),
        )
        .join(Series, Card.series_id == Series.series_id)
        .where(or_(Series.name.op("%")(term), Series.search_vector.op("@@")(tsquery)))
    )

    combined = name_matches.union_all(number_matches, alias_matches, series_matches)
    return [(row.card_id, float(row.score), row.source) for row in db.execute(combined).all()]


def resolve(
    db: Session,
    query: str,
    similarity_threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
    auto_resolve_score: float = AUTO_RESOLVE_SCORE,
    ambiguous_margin: float = AMBIGUOUS_MARGIN,
    max_candidates: int = MAX_CANDIDATES,
) -> CardIdentityResult:
    """入力文字列を card_id へ解決する。

    - RESOLVED  : 最上位候補が auto_resolve_score 以上、かつ次点候補と
                  ambiguous_margin 以上の差がある場合のみ一意に確定する。
    - AMBIGUOUS : 候補はあるが一意に確定できない場合。上位候補一覧を返し、
                  最終判断は呼び出し側（画面での選択等）に委ねる。
    - NOT_FOUND : 候補が1件もない場合。
    """
    term = query.strip()
    if not term:
        return CardIdentityResult(status=CardIdentityStatus.NOT_FOUND, query=query, candidates=[])

    rows = _match_rows(db, term, similarity_threshold)

    best_per_card: dict[UUID, tuple[float, str]] = {}
    for card_id, score, source in rows:
        current = best_per_card.get(card_id)
        if current is None or score > current[0]:
            best_per_card[card_id] = (score, source)

    ranked = sorted(best_per_card.items(), key=lambda kv: kv[1][0], reverse=True)[:max_candidates]
    candidates = [
        CardIdentityCandidate(card_id=card_id, score=score, matched_source=source)
        for card_id, (score, source) in ranked
    ]

    if not candidates:
        return CardIdentityResult(status=CardIdentityStatus.NOT_FOUND, query=query, candidates=[])

    top = candidates[0]
    runner_up_score = candidates[1].score if len(candidates) > 1 else 0.0

    if top.score >= auto_resolve_score and (top.score - runner_up_score) >= ambiguous_margin:
        return CardIdentityResult(
            status=CardIdentityStatus.RESOLVED,
            query=query,
            card_id=top.card_id,
            candidates=candidates,
        )

    return CardIdentityResult(
        status=CardIdentityStatus.AMBIGUOUS, query=query, candidates=candidates
    )
