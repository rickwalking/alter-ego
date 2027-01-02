"""SQLAlchemy models of the companies created in the studio, their limits and use.

``company_limits`` and ``company_usage`` also hold the companies listed in the settings,
and one more row, ``all``, for every company together.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from rag_backend.infrastructure.database.config import Base

_KEY_LENGTH = 64
_ID_LENGTH = 36
_KIND_LENGTH = 24
_NAME_LENGTH = 60
_EMAIL_LENGTH = 255
_HASH_LENGTH = 64
_TITLE_LENGTH = 120


class StudioCompanyModel(Base):
    """One company, as the answers of the person who set it up."""

    __tablename__ = "studio_companies"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    answers: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class CompanyInvitationModel(Base):
    """The one invitation of a company; the link itself is never stored."""

    __tablename__ = "company_invitations"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    email: Mapped[str] = mapped_column(String(_EMAIL_LENGTH), nullable=False)
    token_hash: Mapped[str] = mapped_column(
        String(_HASH_LENGTH), nullable=False, unique=True
    )
    invited_by: Mapped[str] = mapped_column(String(_ID_LENGTH), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class CompanyLimitsModel(Base):
    """What one company may use; NULL is no limit."""

    __tablename__ = "company_limits"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    carousels_per_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    carousels_per_month: Mapped[int | None] = mapped_column(Integer, nullable=True)
    images_per_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    requests_per_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    people: Mapped[int | None] = mapped_column(Integer, nullable=True)
    autopilot: Mapped[bool] = mapped_column(Boolean, nullable=False)
    paused: Mapped[bool] = mapped_column(Boolean, nullable=False)


class CompanyUsageModel(Base):
    """How much of one kind a company used since ``starts_on``.

    It is kept apart from what was made, so deleting that gives nothing back.
    """

    __tablename__ = "company_usage"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    kind: Mapped[str] = mapped_column(String(_KIND_LENGTH), primary_key=True)
    starts_on: Mapped[date] = mapped_column(Date, primary_key=True)
    used: Mapped[int] = mapped_column(Integer, nullable=False)


class CompanyRubricModel(Base):
    """The company a quality rubric belongs to, whatever the name of the rubric says.

    The rubric of the owner, and the one a company starts with, have no row. A retired
    one is kept for the carousels that were created with it, and is not offered again.
    """

    __tablename__ = "company_rubrics"

    rubric_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH), ForeignKey("quality_rubrics.id"), primary_key=True
    )
    company_key: Mapped[str] = mapped_column(
        String(_KEY_LENGTH), nullable=False, index=True
    )
    retired_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class CompanyDocumentModel(Base):
    """The text of a document a company sent; the file itself is not kept.

    The row is the only copy a search reads, so deleting it removes the document.
    """

    __tablename__ = "company_documents"

    id: Mapped[str] = mapped_column(String(_ID_LENGTH), primary_key=True)
    company_key: Mapped[str] = mapped_column(
        String(_KEY_LENGTH), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(_TITLE_LENGTH), nullable=False)
    kind: Mapped[str] = mapped_column(String(_KIND_LENGTH), nullable=False)
    pages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    characters: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


__all__ = [
    "CompanyDocumentModel",
    "CompanyInvitationModel",
    "CompanyLimitsModel",
    "CompanyRubricModel",
    "CompanyUsageModel",
    "StudioCompanyModel",
]
