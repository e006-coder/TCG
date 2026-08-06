"""説明文生成。

「何を伝えるか（reasons/risks に何を含めるか）」は決定的なプログラムロジックのみで
決める。BUY/PASS等の判断やスコアの算出・変更は一切行わない（すでに確定した
DecisionResult / RuleEvaluationResult / ConfidenceResult / ProfitCalculationResult を
読み取って説明するだけ）。

「どう伝えるか（文章化）」はTextGenerator抽象に切り出してある。既定実装は
決定的なテンプレート生成（TemplateTextGenerator）。AIを使う場合はこの抽象を
実装したクラスに差し替えるだけでよく、その場合もAIは文章生成のみを行い、
reasons/risksの中身（事実の選定）には関与しない。
"""

from typing import Protocol

from app.services.explain.constants import (
    CONFIDENCE_RISK_THRESHOLD,
    DATA_VOLUME_RISK_THRESHOLD,
    MARGIN_EXCELLENT_THRESHOLD,
    MARGIN_FAIR_THRESHOLD,
    MARGIN_GOOD_THRESHOLD,
    PROFIT_EXCELLENT_THRESHOLD,
    PROFIT_FAIR_THRESHOLD,
    PROFIT_GOOD_THRESHOLD,
    PROVISIONAL_CONFIDENCE_METRICS,
    ROI_EXCELLENT_THRESHOLD,
    ROI_FAIR_THRESHOLD,
    ROI_GOOD_THRESHOLD,
)
from app.services.explain.schemas import ExplainInput


def _evaluate_roi(roi_percent) -> str:
    if roi_percent >= ROI_EXCELLENT_THRESHOLD:
        level = "非常に高い"
    elif roi_percent >= ROI_GOOD_THRESHOLD:
        level = "良好な"
    elif roi_percent >= ROI_FAIR_THRESHOLD:
        level = "平均的な"
    else:
        level = "低い"
    return f"ROI評価: {level}水準です（ROI {roi_percent}%）"


def _evaluate_profit_amount(profit_amount) -> str:
    if profit_amount >= PROFIT_EXCELLENT_THRESHOLD:
        level = "大きな"
    elif profit_amount >= PROFIT_GOOD_THRESHOLD:
        level = "十分な"
    elif profit_amount >= PROFIT_FAIR_THRESHOLD:
        level = "小さな"
    else:
        level = "僅かな"
    return f"利益額評価: {level}利益が見込めます（利益額 {profit_amount}円）"


def _evaluate_margin(margin_percent) -> str:
    if margin_percent >= MARGIN_EXCELLENT_THRESHOLD:
        level = "高い"
    elif margin_percent >= MARGIN_GOOD_THRESHOLD:
        level = "十分な"
    elif margin_percent >= MARGIN_FAIR_THRESHOLD:
        level = "やや低い"
    else:
        level = "低い"
    return f"利益率評価: {level}水準です（利益率 {margin_percent}%）"


def _evaluate_market_confidence(confidence_result) -> str:
    return (
        f"市場信頼度: {confidence_result.grade.value}"
        f"（confidence_score {confidence_result.confidence_score}点）"
    )


def _evaluate_rule_result(rule_result) -> str:
    if rule_result.approved:
        return (
            f"Rule結果: 絶対条件を全て満たしています（合格: {', '.join(rule_result.passed_rules)}）"
        )
    return f"Rule結果: 絶対条件を満たしていません（不合格: {', '.join(rule_result.failed_rules)}）"


def build_reasons(data: ExplainInput) -> list[str]:
    """理由（ROI評価・利益額評価・利益率評価・市場信頼度・Rule結果）を組み立てる。"""
    return [
        _evaluate_roi(data.price_result.roi_percent),
        _evaluate_profit_amount(data.price_result.profit_amount),
        _evaluate_margin(data.price_result.profit_margin_percent),
        _evaluate_market_confidence(data.confidence_result),
        _evaluate_rule_result(data.rule_result),
    ]


def build_risks(data: ExplainInput) -> list[str]:
    """リスク（Confidence不足・市場データ不足・仮評価項目）を組み立てる。"""
    risks: list[str] = []

    if data.confidence_result.confidence_score < CONFIDENCE_RISK_THRESHOLD:
        risks.append(
            f"Confidence不足: データ信頼度が低く（{data.confidence_result.confidence_score}点）、"
            "参考程度に留めるべきです"
        )

    for factor in data.confidence_result.breakdown:
        if factor.factor_name == "DATA_VOLUME" and factor.raw_score < DATA_VOLUME_RISK_THRESHOLD:
            risks.append(
                "市場データ不足: 価格情報の件数が少なく、価格の代表性が低い可能性があります"
            )
        if factor.factor_name in PROVISIONAL_CONFIDENCE_METRICS:
            risks.append(
                f"仮評価項目: {factor.factor_name}は仮実装のロジックによる参考値のため、"
                "実際の市場状況と乖離する可能性があります"
            )

    return risks


class TextGenerator(Protocol):
    """summary文の生成インターフェース。事実（decision/reasons/risks）は既に確定して
    渡されるため、実装がAIであっても新たな判断や数値計算を行ってはならない。
    """

    def generate_summary(self, decision: str, reasons: list[str], risks: list[str]) -> str: ...


class TemplateTextGenerator:
    """AIを使わない決定的なテンプレート生成。既定の実装。"""

    def generate_summary(self, decision: str, reasons: list[str], risks: list[str]) -> str:
        lead = f"総合判定は【{decision}】です。"
        reason_text = " ".join(reasons)
        if risks:
            risk_text = " 留意点: " + " / ".join(risks)
        else:
            risk_text = ""
        return f"{lead} {reason_text}{risk_text}"
