import uuid

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, uuid_pk


class Favorite(Base, CreatedAtMixin):
    """ユーザーごとのお気に入り登録（Smart Searchのお気に入り状態）。"""

    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "card_id", name="uq_favorites_user_id_card_id"),)

    favorite_id: Mapped[uuid.UUID] = uuid_pk("favorite_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    card_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id"), nullable=False, index=True
    )
