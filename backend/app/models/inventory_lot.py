import uuid

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class InventoryLot(Base, TimestampMixin):
    """在庫ロット。同一カードでも状態(grade/condition)・PSA番号・仕入価格が異なれば別ロットになる。

    重要: 利益はここでは確定しない。estimated_profit / estimated_roi はあくまで想定値。
    実際の確定利益は Sale.net_profit で管理する。
    """

    __tablename__ = "inventory_lots"

    lot_id: Mapped[uuid.UUID] = uuid_pk("lot_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    purchase_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("purchase_items.purchase_item_id"),
        nullable=False,
        index=True,
    )
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
    grade: Mapped[str | None] = mapped_column(String(50))
    condition: Mapped[str | None] = mapped_column(String(50))
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    remaining_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    purchase_price: Mapped[int] = mapped_column(Integer, nullable=False)
    current_price: Mapped[int | None] = mapped_column(Integer)
    estimated_profit: Mapped[int | None] = mapped_column(Integer)
    estimated_roi: Mapped[float | None] = mapped_column(Numeric(5, 2))
    status_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory_statuses.status_id"), nullable=False, index=True
    )
    location: Mapped[str | None] = mapped_column(String(255))

    purchase_item: Mapped["PurchaseItem"] = relationship(back_populates="inventory_lots")
    card: Mapped["Card"] = relationship(back_populates="inventory_lots")
    status: Mapped["InventoryStatus"] = relationship(back_populates="inventory_lots")
    sales: Mapped[list["Sale"]] = relationship(back_populates="lot")
