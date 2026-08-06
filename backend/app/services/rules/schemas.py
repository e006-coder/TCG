from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class PurchaseEvaluationInput(BaseModel):
    """Rule Engineへの入力。カード情報とPrice Engineの計算結果（すでに確定済みの数値）のみを渡す。

    Market Engine・Price Engineの呼び出しはRule Engineの責務外のため、値は
    呼び出し側（将来のDecision Engine等）が用意して渡すこと。
    """

    card_id: UUID
    card_name: str | None = None

    profit_amount: Decimal
    roi_percent: Decimal
    profit_margin_percent: Decimal

    # Market Engineのsource_priority（1=SNKRDUNK成約 ... 4=将来マーケット）。
    # 未取得の場合はNoneとし、MARKET_SOURCE_PRIORITY_MAX系のルールは安全側(不合格)に倒す。
    market_source_priority: int | None = None


class RuleDefinition(BaseModel):
    """rulesテーブルの1行に対応するDTO。"""

    rule_id: UUID
    rule_name: str
    condition_type: str
    threshold: Decimal
    is_enabled: bool
    priority: int


class RuleCheckDetail(BaseModel):
    rule_name: str
    condition_type: str
    threshold: Decimal
    actual_value: Decimal | None
    passed: bool


class RuleEvaluationResult(BaseModel):
    approved: bool
    passed_rules: list[str]
    failed_rules: list[str]
    details: list[RuleCheckDetail] = []
