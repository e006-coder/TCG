import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class Sale(Base, CreatedAtMixin):
    """販売実績。利益（net_profit）はここで確定する。InventoryLotの想定値とは別物。"""

    __tablename__ = "sales"

    sale_id: Mapped[uuid.UUID] = uuid_pk("sale_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    lot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory_lots.lot_id"), nullable=False, index=True
    )
    marketplace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("marketplaces.marketplace_id"), nullable=False, index=True
    )
    sold_price: Mapped[int] = mapped_column(Integer, nullable=False)
    fee: Mapped[int | None] = mapped_column(Integer)
    shipping_cost: Mapped[int | None] = mapped_column(Integer)
    net_profit: Mapped[int] = mapped_column(Integer, nullable=False)
    sold_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    buyer_type: Mapped[str | None] = mapped_column(String(50))

    lot: Mapped["InventoryLot"] = relationship(back_populates="sales")
    marketplace: Mapped["Marketplace"] = relationship(back_populates="sales")
