import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_pk


class Setting(Base, TimestampMixin):
    """ユーザー単位のキー・バリュー設定。

    具体的な設定項目（表示条件のデフォルト値、通知設定等）は未確定のため、
    汎用的な key/value(JSONB) 構造にしている。項目が固まり次第、
    専用カラムを持つ設計に切り替えることも検討する。
    """

    __tablename__ = "settings"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_settings_user_id_key"),)

    setting_id: Mapped[uuid.UUID] = uuid_pk("setting_id")
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.organization_id"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[dict | None] = mapped_column(JSONB)
