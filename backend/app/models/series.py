import uuid
from datetime import date

from sqlalchemy import Boolean, Computed, Date, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk

_SEARCH_VECTOR_EXPR = "to_tsvector('simple', coalesce(name, ''))"


class Series(Base, TimestampMixin):
    __tablename__ = "series"
    __table_args__ = (
        Index(
            "ix_series_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
        Index("ix_series_search_vector", "search_vector", postgresql_using="gin"),
    )

    series_id: Mapped[uuid.UUID] = uuid_pk("series_id")
    game_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("game_titles.game_id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    series_code: Mapped[str | None] = mapped_column(String(50), index=True)
    release_date: Mapped[date | None] = mapped_column(Date)
    is_discontinued: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR, Computed(_SEARCH_VECTOR_EXPR, persisted=True)
    )

    game_title: Mapped["GameTitle"] = relationship(back_populates="series")
    cards: Mapped[list["Card"]] = relationship(back_populates="series")
