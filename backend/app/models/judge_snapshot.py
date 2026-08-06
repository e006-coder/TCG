import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, uuid_pk


class JudgeSnapshot(Base, CreatedAtMixin):
    """判定時点の市場データ・ルール・手数料設定・チャートデータを完全再現するためのスナップショット。"""

    __tablename__ = "judge_snapshots"

    snapshot_id: Mapped[uuid.UUID] = uuid_pk("snapshot_id")
    judge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("judge_histories.judge_id"), nullable=False, index=True
    )

    market_data: Mapped[dict | None] = mapped_column(JSONB)
    rule_setting: Mapped[dict | None] = mapped_column(JSONB)
    fee_setting: Mapped[dict | None] = mapped_column(JSONB)
    chart_data: Mapped[dict | None] = mapped_column(JSONB)

    judge_history: Mapped["JudgeHistory"] = relationship(back_populates="snapshots")
