"""SQLAlchemy models of the slide editor: the draft of a carousel and its versions.

A carousel nobody edited has no rows here.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.infrastructure.database.config import Base

_ID_LENGTH = 36
_BASED_ON_LENGTH = 32
_KIND_LENGTH = 16
_CAROUSEL = "carousel_projects.id"
_USER = "users.id"


class SlideDraftModel(Base):
    """The one draft of a carousel; ``slides`` is empty after it was finished."""

    __tablename__ = "carousel_slide_drafts"

    project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_CAROUSEL, ondelete="CASCADE"), primary_key=True
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    based_on: Mapped[str] = mapped_column(String(_BASED_ON_LENGTH), nullable=False)
    slides: Mapped[list[dict[str, object]] | None] = mapped_column(
        JSON(none_as_null=True), nullable=True
    )
    saved_by: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_USER, ondelete="SET NULL"), nullable=True
    )
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SlideDraftVersionModel(Base):
    """One kept version of the draft."""

    __tablename__ = "carousel_slide_draft_versions"

    project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_CAROUSEL, ondelete="CASCADE"), primary_key=True
    )
    number: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    kind: Mapped[str] = mapped_column(String(_KIND_LENGTH), nullable=False)
    based_on: Mapped[str] = mapped_column(String(_BASED_ON_LENGTH), nullable=False)
    slides: Mapped[list[dict[str, object]]] = mapped_column(JSON, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    saved_by: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_USER, ondelete="SET NULL"), nullable=True
    )
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


__all__ = ["SlideDraftModel", "SlideDraftVersionModel"]
