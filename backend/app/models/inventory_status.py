import uuid

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class InventoryStatus(Base, TimestampMixin):
    """在庫ステータスのマスター（例: IN_STOCK, LISTED, RESERVED, SOLD, DAMAGED, LOST）。"""

    __tablename__ = "inventory_statuses"

    status_id: Mapped[uuid.UUID] = uuid_pk("status_id")
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    inventory_lots: Mapped[list["InventoryLot"]] = relationship(back_populates="status")
