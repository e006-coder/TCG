"""Decision Engine: 仕入判断結果を返す唯一のオーケストレーター。

Rule Engine結果・Price Engine結果・Market情報を受け取り、100点満点でスコアリングして
BUY / NEGOTIATE / HOLD / PASSを返す。Market取得・Price計算・Rule判定・AIモデル利用は
一切行わない。各Engineの結果を統合するだけ。
"""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.services.decision import repository, scorer
from app.services.decision.constants import BUY_THRESHOLD, HOLD_THRESHOLD, NEGOTIATE_THRESHOLD
from app.services.decision.schemas import DecisionInput, DecisionResult, DecisionVerdict


def _round_score(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _score_to_verdict(score: Decimal) -> DecisionVerdict:
    if score >= BUY_THRESHOLD:
        return DecisionVerdict.BUY
    if score >= NEGOTIATE_THRESHOLD:
        return DecisionVerdict.NEGOTIATE
    if score >= HOLD_THRESHOLD:
        return DecisionVerdict.HOLD
    return DecisionVerdict.PASS


def evaluate(data: DecisionInput, weights: dict[str, Decimal]) -> DecisionResult:
    """DB非依存の判定ロジック本体。配点(weights)は呼び出し側が用意する。"""
    total_score, breakdown = scorer.calculate_score(data.price_result, data.market_info, weights)
    total_score = _round_score(total_score)

    reasons: list[str] = []

    if not data.rule_result.approved:
        # Rule EngineがFAILの場合は自動的にPASS。スコアは監査用に算出したまま残す。
        reasons.append(
            f"Rule Engine不合格のため自動PASS（不合格ルール: {', '.join(data.rule_result.failed_rules)}）"
        )
        return DecisionResult(
            score=total_score,
            decision=DecisionVerdict.PASS,
            reasons=reasons,
            failed_rules=data.rule_result.failed_rules,
            score_breakdown=breakdown,
        )

    decision = _score_to_verdict(total_score)
    reasons.append(f"総合スコア{total_score}点 → {decision.value}")
    for item in breakdown:
        reasons.append(f"{item.metric_name}: {item.points}/{item.max_points}点")

    return DecisionResult(
        score=total_score,
        decision=decision,
        reasons=reasons,
        failed_rules=[],
        score_breakdown=breakdown,
    )


def make_decision(db: Session, data: DecisionInput) -> DecisionResult:
    """decision_weightsテーブルから配点を取得し、evaluate()を実行する。"""
    weights = {w.metric_name: Decimal(w.max_points) for w in repository.get_active_weights(db)}
    return evaluate(data, weights)
