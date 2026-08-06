"""Recommendation Engine: Decision Engine結果をもとに仕入候補の優先順位を決定する。

推薦順位付けのみを担当する。価格計算・利益計算・Rule判定・Decisionの変更・AI判断は
一切行わない。各候補のdecision/scoreはDecision Engineが確定した値をそのまま使う。
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.services.recommendation import ranker, repository
from app.services.recommendation.schemas import RecommendationCandidate, RecommendationResult


def evaluate(
    candidates: list[RecommendationCandidate], weights: dict[str, Decimal]
) -> list[RecommendationResult]:
    """DB非依存の順位付けロジック本体。配点(weights)は呼び出し側が用意する。"""
    scored = []
    for candidate in candidates:
        score, breakdown = ranker.calculate_score(candidate, weights)
        reasons = ranker.build_reasons(candidate, breakdown)
        scored.append((candidate, score, breakdown, reasons))

    return ranker.rank_candidates(scored)


def rank(db: Session, candidates: list[RecommendationCandidate]) -> list[RecommendationResult]:
    """recommendation_weightsテーブルから配点を取得し、evaluate()を実行する。"""
    weights = {w.metric_name: Decimal(w.max_points) for w in repository.get_active_weights(db)}
    return evaluate(candidates, weights)
