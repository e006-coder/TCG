"""Explain Engine: Decision Engineの判断理由を説明する。

判断結果の説明生成のみを担当する。BUY/PASS判断・スコア・価格計算・利益計算・
Rule判定は一切変更しない（すでに確定した他Engineの結果を読み取って説明するだけ）。
AIは利用可能だが文章生成のみに限定し、判断ロジックには関与しない
（generator.TextGeneratorを参照）。
"""

from sqlalchemy.orm import Session

from app.services.explain import generator, repository
from app.services.explain.generator import TemplateTextGenerator, TextGenerator
from app.services.explain.schemas import ExplainInput, ExplainResult

_default_text_generator: TextGenerator = TemplateTextGenerator()


def explain(data: ExplainInput, text_generator: TextGenerator | None = None) -> ExplainResult:
    """DB非依存の説明生成ロジック本体。

    text_generatorを差し替えることでAIベースの文章生成に切り替えられるが、
    reasons/risks（何を伝えるか）はtext_generatorに関わらずgenerator.build_*が決める。
    """
    generator_impl = text_generator or _default_text_generator

    reasons = generator.build_reasons(data)
    risks = generator.build_risks(data)
    decision = data.decision_result.decision
    summary = generator_impl.generate_summary(decision.value, reasons, risks)

    return ExplainResult(decision=decision, summary=summary, reasons=reasons, risks=risks)


def explain_and_log(
    db: Session, data: ExplainInput, text_generator: TextGenerator | None = None
) -> ExplainResult:
    """explain()を実行し、結果をexplain_logsに保存する。"""
    result = explain(data, text_generator)
    repository.save_explain_log(db, data.judge_id, result)
    db.commit()
    return result
