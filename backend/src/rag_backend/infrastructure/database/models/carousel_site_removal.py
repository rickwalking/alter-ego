"""SQLAlchemy model of a published carousel that a person took off the site.

A row says the carousel was on the site before. One that never was has none, so its
blog post and its pictures stay private.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.infrastructure.database.config import Base

_ID_LENGTH = 36


class CarouselSiteRemovalModel(Base):
    """One carousel that is off the site; publishing it again removes the row."""

    __tablename__ = "carousel_site_removals"

    project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey("carousel_projects.id", ondelete="CASCADE"),
        primary_key=True,
    )
    removed_by: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    removed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


__all__ = ["CarouselSiteRemovalModel"]
