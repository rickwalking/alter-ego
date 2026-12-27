"""SQLAlchemy models of the autopilot run from the dashboard.

A carousel or a studio nobody turned it on for has no row here.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.infrastructure.database.config import Base

_ID_LENGTH = 36
_KEY_LENGTH = 64
_PHASE_LENGTH = 50
_REASON_LENGTH = 32
_DETAIL_LENGTH = 200
_USER = "users.id"


class StepApprovals:
    """What an automatic approval of steps keeps: who asked for it and why it stopped.

    The ``*_version`` columns hold the carousel's ``lock_version`` at that moment.
    """

    project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey("carousel_projects.id", ondelete="CASCADE"),
        primary_key=True,
    )
    is_on: Mapped[bool] = mapped_column(Boolean, nullable=False)
    set_by: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_USER, ondelete="SET NULL"), nullable=True
    )
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    stop_reason: Mapped[str | None] = mapped_column(
        String(_REASON_LENGTH), nullable=True
    )
    stop_detail: Mapped[str | None] = mapped_column(
        String(_DETAIL_LENGTH), nullable=True
    )
    stop_phase: Mapped[str | None] = mapped_column(String(_PHASE_LENGTH), nullable=True)
    stop_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stopped_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    approved_phase: Mapped[str | None] = mapped_column(
        String(_PHASE_LENGTH), nullable=True
    )
    approved_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class CarouselAutopilotModel(StepApprovals, Base):
    """The autopilot of one carousel."""

    __tablename__ = "carousel_autopilot"


class CarouselPictureStartModel(StepApprovals, Base):
    """A carousel whose pictures start by themselves once its texts pass the checks.

    A carousel made before that, or by the owner's own autopilot, has no row.
    """

    __tablename__ = "carousel_picture_starts"


class StudioAutopilotDefaultModel(Base):
    """Whether new carousels of one studio start with the autopilot on."""

    __tablename__ = "studio_autopilot_defaults"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    is_on: Mapped[bool] = mapped_column(Boolean, nullable=False)
    set_by: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_USER, ondelete="SET NULL"), nullable=True
    )
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


__all__ = ["CarouselAutopilotModel", "StudioAutopilotDefaultModel"]
