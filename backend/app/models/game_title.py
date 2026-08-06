import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class GameTitle(Base, TimestampMixin):
    __tablename__ = "game_titles"

    game_id: Mapped[uuid.UUID] = uuid_pk("game_id")
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    series: Mapped[list["Series"]] = relationship(back_populates="game_title")
