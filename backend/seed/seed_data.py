"""初期マスターデータ投入スクリプト。再実行しても重複登録されない（既存レコードはスキップ）。"""

from decimal import Decimal

from app.core.database import SessionLocal
from app.models import (
    ConfidenceWeight,
    DecisionWeight,
    GameTitle,
    InventoryStatus,
    Marketplace,
    OpportunityRule,
    RecommendationWeight,
    Rule,
)
from app.services.confidence.constants import DEFAULT_WEIGHTS as DEFAULT_CONFIDENCE_WEIGHTS
from app.services.decision.constants import DEFAULT_WEIGHTS as DEFAULT_DECISION_WEIGHTS
from app.services.opportunity.constants import DEFAULT_RULES as DEFAULT_OPPORTUNITY_RULES
from app.services.recommendation.constants import DEFAULT_WEIGHTS as DEFAULT_RECOMMENDATION_WEIGHTS
from app.services.rules.constants import DEFAULT_RULES

GAME_TITLES = [
    {"name": "Pokemon", "code": "POKEMON"},
    {"name": "One Piece", "code": "ONE_PIECE"},
    {"name": "遊戯王", "code": "YUGIOH"},
    {"name": "Dragon Ball", "code": "DRAGON_BALL"},
    {"name": "Duel Masters", "code": "DUEL_MASTERS"},
    {"name": "Disney", "code": "DISNEY"},
]

MARKETPLACES = [
    {"name": "SNKRDUNK", "code": "SNKRDUNK", "fee_rate": Decimal("0.00")},
    {"name": "BIGWEB", "code": "BIGWEB", "fee_rate": Decimal("0.00")},
]

INVENTORY_STATUSES = [
    {"code": "IN_STOCK", "name": "在庫あり", "sort_order": 1},
    {"code": "LISTED", "name": "出品中", "sort_order": 2},
    {"code": "RESERVED", "name": "予約済み", "sort_order": 3},
    {"code": "SOLD", "name": "売却済み", "sort_order": 4},
    {"code": "DAMAGED", "name": "破損", "sort_order": 5},
    {"code": "LOST", "name": "紛失・所在不明", "sort_order": 6},
]


def seed() -> None:
    db = SessionLocal()
    try:
        for row in GAME_TITLES:
            exists = db.query(GameTitle).filter(GameTitle.code == row["code"]).first()
            if not exists:
                db.add(GameTitle(name=row["name"], code=row["code"]))

        for row in MARKETPLACES:
            exists = db.query(Marketplace).filter(Marketplace.code == row["code"]).first()
            if not exists:
                db.add(Marketplace(name=row["name"], code=row["code"], fee_rate=row["fee_rate"]))

        for row in INVENTORY_STATUSES:
            exists = db.query(InventoryStatus).filter(InventoryStatus.code == row["code"]).first()
            if not exists:
                db.add(
                    InventoryStatus(
                        code=row["code"], name=row["name"], sort_order=row["sort_order"]
                    )
                )

        for row in DEFAULT_RULES:
            exists = db.query(Rule).filter(Rule.rule_name == row["rule_name"]).first()
            if not exists:
                db.add(
                    Rule(
                        rule_name=row["rule_name"],
                        condition_type=row["condition_type"],
                        threshold=row["threshold"],
                        priority=row["priority"],
                    )
                )

        for row in DEFAULT_DECISION_WEIGHTS:
            exists = (
                db.query(DecisionWeight)
                .filter(DecisionWeight.metric_name == row["metric_name"])
                .first()
            )
            if not exists:
                db.add(DecisionWeight(metric_name=row["metric_name"], max_points=row["max_points"]))

        for row in DEFAULT_CONFIDENCE_WEIGHTS:
            exists = (
                db.query(ConfidenceWeight)
                .filter(ConfidenceWeight.metric_name == row["metric_name"])
                .first()
            )
            if not exists:
                db.add(
                    ConfidenceWeight(metric_name=row["metric_name"], max_points=row["max_points"])
                )

        for row in DEFAULT_RECOMMENDATION_WEIGHTS:
            exists = (
                db.query(RecommendationWeight)
                .filter(RecommendationWeight.metric_name == row["metric_name"])
                .first()
            )
            if not exists:
                db.add(
                    RecommendationWeight(
                        metric_name=row["metric_name"], max_points=row["max_points"]
                    )
                )

        for row in DEFAULT_OPPORTUNITY_RULES:
            exists = (
                db.query(OpportunityRule)
                .filter(OpportunityRule.opportunity_type == row["opportunity_type"])
                .first()
            )
            if not exists:
                db.add(
                    OpportunityRule(
                        opportunity_type=row["opportunity_type"], threshold=row["threshold"]
                    )
                )

        db.commit()
        print(
            f"Seeded {len(GAME_TITLES)} game_titles, {len(MARKETPLACES)} marketplaces, "
            f"{len(INVENTORY_STATUSES)} inventory_statuses, {len(DEFAULT_RULES)} rules, "
            f"{len(DEFAULT_DECISION_WEIGHTS)} decision_weights, "
            f"{len(DEFAULT_CONFIDENCE_WEIGHTS)} confidence_weights, "
            f"{len(DEFAULT_RECOMMENDATION_WEIGHTS)} recommendation_weights, "
            f"{len(DEFAULT_OPPORTUNITY_RULES)} opportunity_rules (skipped existing)."
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
