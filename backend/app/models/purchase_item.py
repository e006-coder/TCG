import uuid

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class PurchaseItem(Base, CreatedAtMixin):
    """仕入れ明細。同一カードでも状態(grade/condition)・仕入価格ごとに行を分ける。"""

    __tablename__ = "purchase_items"

    purchase_item_id: Mapped[uuid.UUID] = uuid_pk("purchase_item_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    purchase_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("purchases.purchase_id"), nullable=False, index=True
    )
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
    grade: Mapped[str | None] = mapped_column(String(50))
    condition: Mapped[str | None] = mapped_column(String(50))
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[int] = mapped_column(Integer, nullable=False)
    total_cost: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str | None] = mapped_column(String(50))
    snkrdunk_url: Mapped[str | None] = mapped_column(Text)
    bigweb_url: Mapped[str | None] = mapped_column(Text)

    # 鑑定品管理・トレーサビリティ・仕入チャネル拡張のための追加項目
    serial_number: Mapped[str | None] = mapped_column(String(100), index=True)
    psa_cert_no: Mapped[str | None] = mapped_column(String(50), index=True)
    barcode: Mapped[str | None] = mapped_column(String(100), index=True)
    purchase_source: Mapped[str | None] = mapped_column(String(50))
    seller_name: Mapped[str | None] = mapped_column(String(255))
    seller_id: Mapped[str | None] = mapped_column(String(100))
    purchase_method: Mapped[str | None] = mapped_column(String(50))
    invoice_no: Mapped[str | None] = mapped_column(String(100))
    receipt_url: Mapped[str | None] = mapped_column(Text)

    purchase: Mapped["Purchase"] = relationship(back_populates="items")
    card: Mapped["Card"] = relationship(back_populates="purchase_items")
    inventory_lots: Mapped[list["InventoryLot"]] = relationship(back_populates="purchase_item")
