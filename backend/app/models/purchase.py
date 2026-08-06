import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class Purchase(Base, CreatedAtMixin):
    """仕入れヘッダー。明細は PurchaseItem で管理する。"""

    __tablename__ = "purchases"

    purchase_id: Mapped[uuid.UUID] = uuid_pk("purchase_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    supplier: Mapped[str | None] = mapped_column(String(255))
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    shipping_cost: Mapped[int | None] = mapped_column(Integer)
    memo: Mapped[str | None] = mapped_column(Text)

    items: Mapped[list["PurchaseItem"]] = relationship(back_populates="purchase")
