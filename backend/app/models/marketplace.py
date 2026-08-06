import uuid

from sqlalchemy import Boolean, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class Marketplace(Base, CreatedAtMixin):
    __tablename__ = "marketplaces"

    marketplace_id: Mapped[uuid.UUID] = uuid_pk("marketplace_id")
    name: Mapped[str | None] = mapped_column(String(100))
    code: Mapped[str | None] = mapped_column(String(50))
    fee_rate: Mapped[float | None] = mapped_column(Numeric(5, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    market_prices: Mapped[list["MarketPrice"]] = relationship(back_populates="marketplace")
    sales: Mapped[list["Sale"]] = relationship(back_populates="marketplace")
    price_snapshots: Mapped[list["PriceSnapshot"]] = relationship(back_populates="marketplace")
