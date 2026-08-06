import uuid

from sqlalchemy import Boolean, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_pk


class RecommendationWeight(Base, TimestampMixin):
    """Recommendation Engineの配点マスター（100点満点の内訳）。DB駆動でコード変更なしに調整可能。"""

    __tablename__ = "recommendation_weights"

    weight_id: Mapped[uuid.UUID] = uuid_pk("weight_id")
    metric_name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    max_points: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
