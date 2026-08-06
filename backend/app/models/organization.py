import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class Organization(Base, TimestampMixin):
    """テナント境界。全ての業務データ（watchlists/favorites/search_logs/judge_histories/
    inventory/purchase_history/sales_history/settings 等）はこの organization_id に紐付く。

    現時点では1組織のみ運用するが、将来の複数店舗・複数法人・SaaS化に備え、
    業務データは必ず organization_id を持つ設計にする。
    """

    __tablename__ = "organizations"

    organization_id: Mapped[uuid.UUID] = uuid_pk("organization_id")
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(back_populates="organization")
