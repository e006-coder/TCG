import uuid

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class CardExternalMapping(Base, CreatedAtMixin):
    """外部サービス上のカードIDとのマッピング。1カードに対して複数サービスを紐付け可能。"""

    __tablename__ = "card_external_mappings"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "external_card_id",
            name="uq_card_external_mappings_provider_external_card_id",
        ),
        Index("ix_card_external_mappings_card_id", "card_id"),
    )

    mapping_id: Mapped[uuid.UUID] = uuid_pk("mapping_id")
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    external_card_id: Mapped[str] = mapped_column(String(255), nullable=False)
    external_url: Mapped[str | None] = mapped_column(Text)

    card: Mapped["Card"] = relationship(back_populates="external_mappings")
