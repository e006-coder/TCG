from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.services.confidence.schemas import ConfidenceResult
from app.services.decision.schemas import DecisionResult
from app.services.explain.schemas import ExplainResult
from app.services.opportunity.schemas import OpportunityResult
from app.services.pricing.schemas import ProfitCalculationResult
from app.services.recommendation.schemas import RecommendationResult
from app.services.rules.schemas import RuleEvaluationResult


class AnalysisRequest(BaseModel):
    """9 Engine統合フローの入力。

    Card Identity Engineへの検索クエリに加え、各Engineの計算に必要だが
    他Engineの出力からは得られない値（仕入コスト、資金拘束期間など）を
    呼び出し側から受け取る。Application Layer自身はこれらの値を計算しない。
    """

    query: str

    # Price Engine入力（Market Engineの結果からは得られない、仕入側の実費用）
    purchase_price: Decimal
    purchase_fee: Decimal = Decimal("0")
    shipping_cost: Decimal = Decimal("0")
    grading_fee: Decimal = Decimal("0")
    sell_fee_rate: Decimal = Decimal("0")
    # Market Engineに価格データが全くない場合に使う販売価格の代替値
    sell_price_override: Decimal | None = None

    # Decision EngineのMarketInfo入力（Market/Confidence Engineの出力に含まれないため必須）
    price_advantage_percent: Decimal = Decimal("0")
    liquidity_score: Decimal = Decimal("0")

    # Recommendation EngineのInventoryInfo入力
    # existing_stock_quantityを省略した場合はinventory_lotsから実数量を集計する（新たな判定ロジックではなく単純集計）
    existing_stock_quantity: int | None = None
    capital_lockup_days: int

    # Opportunity EngineのMarketPriceInput拡張項目（既存Engineからは算出されないため任意入力）
    average_30d_price: Decimal | None = None
    price_7d_ago: Decimal | None = None
    listing_count_current: int | None = None
    listing_count_previous: int | None = None


class CardSummary(BaseModel):
    """出力に含める最小限のカード情報。"""

    card_id: UUID
    name: str
    card_number: str
    series_id: UUID
    rarity: str | None = None

    model_config = {"from_attributes": True}


class AnalysisResult(BaseModel):
    """API用レスポンススキーマ。9 Engineの結果をそのまま統合したもの
    （Application Layerで新たな判定・計算は行わない）。
    """

    card: CardSummary
    price_result: ProfitCalculationResult
    rule_result: RuleEvaluationResult
    confidence_result: ConfidenceResult
    decision_result: DecisionResult
    explain_result: ExplainResult
    recommendation_result: RecommendationResult
    opportunity_results: list[OpportunityResult]
