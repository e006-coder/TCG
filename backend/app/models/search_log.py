import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, uuid_pk


class SearchLog(Base, CreatedAtMixin):
    """Card Identity Engineへの検索クエリと解決結果の履歴。"""

    __tablename__ = "search_logs"

    search_log_id: Mapped[uuid.UUID] = uuid_pk("search_log_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    query: Mapped[str] = mapped_column(Text, nullable=False)
    resolved_status: Mapped[str] = mapped_column(String(20), nullable=False)
    resolved_card_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cards.card_id")
    )
