import uuid

from sqlalchemy import Boolean, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_pk


class Rule(Base, TimestampMixin):
    """Rule Engineの絶対条件マスター。AIではなくDB駆動のプログラムロジックで評価する。

    condition_type は evaluator.py が解釈する固定の識別子（例: PROFIT_MIN, ROI_MIN,
    MARGIN_MIN, MARKET_SOURCE_PRIORITY_MAX）。閾値(threshold)・有効/無効(is_enabled)・
    評価順序(priority)はこのテーブル経由でコード変更なしに調整できる。
    """

    __tablename__ = "rules"

    rule_id: Mapped[uuid.UUID] = uuid_pk("rule_id")
    rule_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    condition_type: Mapped[str] = mapped_column(String(50), nullable=False)
    threshold: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
