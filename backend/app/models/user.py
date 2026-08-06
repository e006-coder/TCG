import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class User(Base, TimestampMixin):
    """ローカルログイン前提のユーザー。

    - hashed_password は nullable。将来OAuth（Google/Apple）専用アカウントを追加する際、
      パスワードなしのユーザーを許容できるようにするため。OAuth連携自体は将来
      `user_oauth_identities`（provider, provider_user_id, user_id FK）のような
      別テーブルで追加する想定で、このテーブルは変更しない。
    - 権限（roles）は現時点では実装しない。単一の role カラムを持たせず、
      将来 roles / user_roles（多対多）を素直に追加できるようにしている。
    """

    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = uuid_pk("user_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str | None] = mapped_column(String(255))
    display_name: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    organization: Mapped["Organization"] = relationship(back_populates="users")
