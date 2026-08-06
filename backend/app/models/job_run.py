import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, uuid_pk


class JobRun(Base):
    """Job Layer（app/jobs/）の実行履歴。

    各Jobのrun()が開始時・終了時にRepository経由で書き込むだけの監査ログで、
    判断ロジックはここに一切書かない。processed/success/failure件数は各Jobの
    バッチ処理が実際に扱った件数をそのまま記録する。
    """

    __tablename__ = "job_runs"

    job_run_id: Mapped[uuid.UUID] = uuid_pk("job_run_id")
    job_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    success_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
