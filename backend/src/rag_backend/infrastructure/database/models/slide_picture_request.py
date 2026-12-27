"""SQLAlchemy model of a picture a person asked for on one slide."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.infrastructure.database.config import Base

_ID_LENGTH = 36
_NAME_LENGTH = 64


class SlidePictureRequestModel(Base):
    """One request, from the wish to the picture or the question back."""

    __tablename__ = "carousel_slide_picture_requests"

    id: Mapped[str] = mapped_column(String(_ID_LENGTH), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey("carousel_projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    slide_index: Mapped[int] = mapped_column(Integer, nullable=False)
    user_id: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    state: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    wish: Mapped[str] = mapped_column(Text, nullable=False)
    style: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    source: Mapped[str | None] = mapped_column(String(_NAME_LENGTH), nullable=True)
    mode: Mapped[str | None] = mapped_column(String(_NAME_LENGTH), nullable=True)
    scene: Mapped[str] = mapped_column(Text, nullable=False)
    said: Mapped[str] = mapped_column(Text, nullable=False)
    picture: Mapped[str | None] = mapped_column(String(_NAME_LENGTH), nullable=True)
    problem: Mapped[str | None] = mapped_column(String(_NAME_LENGTH), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    beat_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index("ix_slide_picture_requests_project", "project_id", "created_at"),
    )


__all__ = ["SlidePictureRequestModel"]
