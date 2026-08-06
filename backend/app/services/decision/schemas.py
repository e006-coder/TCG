from decimal import Decimal
from enum import Enum

from pydantic import BaseModel

from app.services.pricing.schemas import ProfitCalculationResult
from app.services.rules.schemas import RuleEvaluationResult


class MarketInfo(BaseModel):
    """Decision Engineへ渡す市場情報。Market Engineの取得結果を呼び出し側が整形して渡す
    （Decision Engine自身は市場データを取得しない）。
    """

    # Market Engineのsource_priority（1=SNKRDUNK成約 ... 4=将来マーケット）。市場信頼性の採点に使う。
    source_priority: int
    # 価格優位性(%): 仕入価格が市場価格よりどれだけ有利かを呼び出し側が算出した値。
    price_advantage_percent: Decimal
    # 流動性スコア(0-100): 直近の出品数・成約数等から呼び出し側が算出した値。
    liquidity_score: Decimal


class DecisionInput(BaseModel):
    """Decision Engineへの入力。Price Engine結果・Rule Engine結果・Market情報を統合するだけで、
    Decision Engine自身はこれらの計算・判定・取得を一切行わない。
    """

    price_result: ProfitCalculationResult
    rule_result: RuleEvaluationResult
    market_info: MarketInfo


class DecisionVerdict(str, Enum):
    BUY = "BUY"
    NEGOTIATE = "NEGOTIATE"
    HOLD = "HOLD"
    PASS = "PASS"


class ScoreBreakdownItem(BaseModel):
    metric_name: str
    points: Decimal
    max_points: Decimal


class DecisionResult(BaseModel):
    score: Decimal
    decision: DecisionVerdict
    reasons: list[str]
    failed_rules: list[str]
    score_breakdown: list[ScoreBreakdownItem] = []
