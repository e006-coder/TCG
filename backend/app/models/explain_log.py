import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, uuid_pk


class ExplainLog(Base, CreatedAtMixin):
    """Explain Engineが生成した説明文の保存（監査・再現性のため）。

    judge_id は対応する judge_histories 行への参照（あれば）。既存の
    judge_histories テーブル自体は変更しない。
    """

    __tablename__ = "explain_logs"

    explain_log_id: Mapped[uuid.UUID] = uuid_pk("explain_log_id")
    judge_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("judge_histories.judge_id"), index=True
    )
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    reasons: Mapped[list] = mapped_column(JSONB, nullable=False)
    risks: Mapped[list] = mapped_column(JSONB, nullable=False)
