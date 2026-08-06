"""Card分析フロー全体のOrchestrator。

呼び出し順序: Card Identity → Market → Price → Rule → Confidence → Decision →
Explain → Recommendation → Opportunity

各Engineの内部ロジックには一切手を加えず、あるEngineの出力を次のEngineの入力へ
機械的に変換して受け渡すだけ（新しい判定ロジック・計算処理はここに追加しない）。
"""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Card, InventoryLot
from app.schemas.card_identity import CardIdentityStatus
from app.services import card_identity_engine
from app.services.analysis.constants import (
    DEFAULT_DATA_COUNT_WHEN_NO_MARKET_DATA,
    DEFAULT_SOURCE_PRIORITY_WHEN_NO_MARKET_DATA,
)
from app.services.analysis.exceptions import CardNotResolvedError, NoMarketDataError
from app.services.analysis.schemas import AnalysisRequest, AnalysisResult, CardSummary
from app.services.confidence.schemas import ConfidenceEvaluationInput
from app.services.confidence.service import calculate_confidence
from app.services.decision.schemas import DecisionInput, MarketInfo
from app.services.decision.service import make_decision
from app.services.explain.schemas import ExplainInput
from app.services.explain.service import explain
from app.services.market.service import get_best_price, get_latest_by_marketplace
from app.services.opportunity.schemas import MarketPriceInput as OpportunityMarketPriceInput
from app.services.opportunity.schemas import OpportunityInput
from app.services.opportunity.service import detect
from app.services.pricing.schemas import ProfitCalculationInput
from app.services.pricing.service import calculate_profit
from app.services.recommendation.schemas import InventoryInfo, RecommendationCandidate
from app.services.recommendation.service import rank
from app.services.rules.schemas import PurchaseEvaluationInput
from app.services.rules.service import evaluate_purchase


def _resolve_card(db: Session, query: str) -> Card:
    """Step 1: Card Identity Engine。"""
    identity_result = card_identity_engine.resolve(db, query)
    if identity_result.status != CardIdentityStatus.RESOLVED or identity_result.card_id is None:
        raise CardNotResolvedError(
            f"status={identity_result.status.value}, "
            f"candidates={[str(c.card_id) for c in identity_result.candidates]}"
        )

    card = db.get(Card, identity_result.card_id)
    if card is None:
        # Card Identity Engineがcard_idを返したにもかかわらずcards行が見つからない状態は
        # 通常発生しないが、防御的に扱う。
        raise CardNotResolvedError(
            f"card_id={identity_result.card_id} was resolved but not found in cards"
        )
    return card


def _existing_stock_quantity(db: Session, card_id: UUID) -> int:
    """カードの在庫状況を単純集計する（判定ロジックではなく単なる合計）。"""
    stmt = select(func.coalesce(func.sum(InventoryLot.remaining_quantity), 0)).where(
        InventoryLot.card_id == card_id, InventoryLot.remaining_quantity > 0
    )
    return int(db.execute(stmt).scalar_one())


def _extract_price(snapshot) -> Decimal | None:
    """MarketSnapshotから代表価格を選ぶ（成約値優先、なければ出品値、なければprice）。単純な選択でしかない。"""
    if snapshot is None:
        return None
    return snapshot.sold_price or snapshot.listing_price or snapshot.price


def run_analysis(db: Session, request: AnalysisRequest) -> AnalysisResult:
    # --- ① Card Identity ---
    card = _resolve_card(db, request.query)

    # --- ② Market ---
    best_price = get_best_price(db, card.card_id)
    market_snapshots = get_latest_by_marketplace(db, card.card_id)

    source_priority = (
        best_price.source_priority
        if best_price is not None
        else DEFAULT_SOURCE_PRIORITY_WHEN_NO_MARKET_DATA
    )
    captured_at = best_price.captured_at if best_price is not None else datetime.now(timezone.utc)

    sell_price = request.sell_price_override or _extract_price(best_price)
    if sell_price is None:
        raise NoMarketDataError(
            f"card_id={card.card_id}: Market Engineに価格データがなく、sell_price_overrideも未指定"
        )

    # --- ③ Price ---
    price_result = calculate_profit(
        ProfitCalculationInput(
            purchase_price=request.purchase_price,
            purchase_fee=request.purchase_fee,
            shipping_cost=request.shipping_cost,
            grading_fee=request.grading_fee,
            sell_price=sell_price,
            sell_fee_rate=request.sell_fee_rate,
        )
    )

    # --- ④ Rule ---
    rule_result = evaluate_purchase(
        db,
        PurchaseEvaluationInput(
            card_id=card.card_id,
            card_name=card.name,
            profit_amount=price_result.profit_amount,
            roi_percent=price_result.roi_percent,
            profit_margin_percent=price_result.profit_margin_percent,
            market_source_priority=source_priority,
        ),
    )

    # --- ⑤ Confidence ---
    data_count = DEFAULT_DATA_COUNT_WHEN_NO_MARKET_DATA
    if best_price is not None:
        data_count = (best_price.listing_count or 0) + (best_price.sold_count or 0)

    confidence_result = calculate_confidence(
        db,
        ConfidenceEvaluationInput(
            source_priority=source_priority,
            captured_at=captured_at,
            data_count=data_count,
            market_price_points=[
                p for p in (_extract_price(s) for s in market_snapshots) if p is not None
            ],
        ),
    )

    # --- ⑥ Decision ---
    decision_result = make_decision(
        db,
        DecisionInput(
            price_result=price_result,
            rule_result=rule_result,
            market_info=MarketInfo(
                source_priority=source_priority,
                price_advantage_percent=request.price_advantage_percent,
                liquidity_score=request.liquidity_score,
            ),
        ),
    )

    # --- ⑦ Explain ---
    explain_result = explain(
        ExplainInput(
            judge_id=None,
            price_result=price_result,
            rule_result=rule_result,
            decision_result=decision_result,
            confidence_result=confidence_result,
        )
    )

    # --- ⑧ Recommendation ---
    existing_stock_quantity = (
        request.existing_stock_quantity
        if request.existing_stock_quantity is not None
        else _existing_stock_quantity(db, card.card_id)
    )
    recommendation_results = rank(
        db,
        [
            RecommendationCandidate(
                card_id=card.card_id,
                decision_result=decision_result,
                confidence_result=confidence_result,
                inventory_info=InventoryInfo(
                    existing_stock_quantity=existing_stock_quantity,
                    capital_lockup_days=request.capital_lockup_days,
                ),
            )
        ],
    )
    recommendation_result = recommendation_results[0]

    # --- ⑨ Opportunity ---
    opportunity_results = detect(
        db,
        OpportunityInput(
            card_id=card.card_id,
            market_price=OpportunityMarketPriceInput(
                current_price=sell_price,
                average_30d_price=request.average_30d_price,
                price_7d_ago=request.price_7d_ago,
                listing_count_current=request.listing_count_current,
                listing_count_previous=request.listing_count_previous,
                market_prices=[
                    p for p in (_extract_price(s) for s in market_snapshots) if p is not None
                ],
            ),
            recommendation_result=recommendation_result,
            confidence_result=confidence_result,
        ),
    )

    return AnalysisResult(
        card=CardSummary.model_validate(card),
        price_result=price_result,
        rule_result=rule_result,
        confidence_result=confidence_result,
        decision_result=decision_result,
        explain_result=explain_result,
        recommendation_result=recommendation_result,
        opportunity_results=opportunity_results,
    )
