import uuid

from sqlalchemy import Boolean, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_pk


class OpportunityRule(Base, TimestampMixin):
    """Opportunity Engineの検知閾値マスター。DB駆動でコード変更なしに調整可能。

    opportunity_type: PRICE_DROP / PRICE_SPIKE / MARKET_GAP / SUPPLY_DROP
    threshold: 検知ルールごとの閾値（%表記の数値。例: PRICE_DROP=80 は「30日平均の80%以下」）
    """

    __tablename__ = "opportunity_rules"

    rule_id: Mapped[uuid.UUID] = uuid_pk("rule_id")
    opportunity_type: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    threshold: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
