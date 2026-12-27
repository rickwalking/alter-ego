"""SQLAlchemy models of publishing on LinkedIn.

A company nobody connected, and a carousel nobody asked to post, has no row here.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.infrastructure.database.config import Base

_ID_LENGTH = 36
_KEY_LENGTH = 64
_MEMBER_LENGTH = 100
_NAME_LENGTH = 200
_STATE_LENGTH = 32
_LANGUAGE_LENGTH = 2
_URN_LENGTH = 200
_USER = "users.id"


class LinkedInConnectionModel(Base):
    """The LinkedIn profile a company publishes on. The token is encrypted."""

    __tablename__ = "linkedin_connections"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    member_id: Mapped[str] = mapped_column(String(_MEMBER_LENGTH), nullable=False)
    member_name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    encrypted_token: Mapped[str] = mapped_column(Text, nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    connected_by: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_USER, ondelete="SET NULL"), nullable=True
    )
    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class LinkedInVisitModel(Base):
    """A person on the way to LinkedIn and back. Only the hash of the secret is kept."""

    __tablename__ = "linkedin_visits"

    state_hash: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_USER, ondelete="CASCADE"), nullable=False
    )
    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class LinkedInPostModel(Base):
    """The post of one carousel in one language.

    ``claim_id`` names the sender that works on it, and ``posting_at`` is the moment
    LinkedIn was told to post.
    """

    __tablename__ = "linkedin_posts"

    project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey("carousel_projects.id", ondelete="CASCADE"),
        primary_key=True,
    )
    language: Mapped[str] = mapped_column(String(_LANGUAGE_LENGTH), primary_key=True)
    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), nullable=False)
    state: Mapped[str] = mapped_column(String(_STATE_LENGTH), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    claim_id: Mapped[str | None] = mapped_column(String(_ID_LENGTH), nullable=True)
    claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    posting_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    urn: Mapped[str | None] = mapped_column(String(_URN_LENGTH), nullable=True)
    problem: Mapped[str | None] = mapped_column(String(_STATE_LENGTH), nullable=True)
    asked_by: Mapped[str | None] = mapped_column(
        String(_ID_LENGTH), ForeignKey(_USER, ondelete="SET NULL"), nullable=True
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


__all__ = ["LinkedInConnectionModel", "LinkedInPostModel", "LinkedInVisitModel"]
