import uuid

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class CardImage(Base, TimestampMixin):
    """カード画像メタデータ。画像本体はS3互換ストレージに保存し、DBにはURL/メタデータのみを持つ。"""

    __tablename__ = "card_images"

    image_id: Mapped[uuid.UUID] = uuid_pk("image_id")
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
    provider: Mapped[str | None] = mapped_column(String(50))
    image_url: Mapped[str | None] = mapped_column(Text)

    storage_key: Mapped[str | None] = mapped_column(String(500), unique=True)
    thumbnail_url: Mapped[str | None] = mapped_column(Text)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    mime_type: Mapped[str | None] = mapped_column(String(100))
    file_size: Mapped[int | None] = mapped_column(Integer)
    sha256_hash: Mapped[str | None] = mapped_column(String(64), unique=True)

    card: Mapped["Card"] = relationship(back_populates="images")
