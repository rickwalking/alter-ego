"""SQLAlchemy models of the channels a company connected and of what it publishes there.

The first two tables name the channel, so another one needs no new table.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from rag_backend.infrastructure.database.config import Base

_KEY_LENGTH = 64
_CHANNEL_LENGTH = 24
_ID_LENGTH = 36
_ACCOUNT_LENGTH = 64
_NAME_LENGTH = 255
_CODE_LENGTH = 64
_HASH_LENGTH = 64
_KIND_LENGTH = 32


class CompanyChannelModel(Base):
    """The account a company connected on one channel, with its token sealed.

    ``problem`` is set when the channel refused the token, and ``renewal_problem`` when
    only the last renewal failed and the token may still work.
    """

    __tablename__ = "company_channels"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    channel: Mapped[str] = mapped_column(String(_CHANNEL_LENGTH), primary_key=True)
    sealed_token: Mapped[str] = mapped_column(Text, nullable=False)
    account_id: Mapped[str] = mapped_column(String(_ACCOUNT_LENGTH), nullable=False)
    account_name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    connected_by: Mapped[str] = mapped_column(String(_ID_LENGTH), nullable=False)
    connected_by_name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    renewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    renewal_tried_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    renewal_problem: Mapped[str | None] = mapped_column(
        String(_CODE_LENGTH), nullable=True
    )
    problem: Mapped[str | None] = mapped_column(String(_CODE_LENGTH), nullable=True)
    automatic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CompanyPublicationModel(Base):
    """One carousel on one channel: asked for, on its way, out, failed or left out.

    The primary key allows one post for a carousel. ``container_id`` is stored before the
    post is made, so a later attempt finishes the same one. ``pictures_key`` is the hash
    of the address the channel fetches the slides from, and is there only meanwhile.
    """

    __tablename__ = "company_publications"

    carousel_project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey("carousel_projects.id", ondelete="CASCADE"),
        primary_key=True,
    )
    channel: Mapped[str] = mapped_column(String(_CHANNEL_LENGTH), primary_key=True)
    company_key: Mapped[str] = mapped_column(
        String(_KEY_LENGTH), nullable=False, index=True
    )
    state: Mapped[str] = mapped_column(String(_CHANNEL_LENGTH), nullable=False)
    origin: Mapped[str] = mapped_column(String(_CHANNEL_LENGTH), nullable=False)
    asked_by: Mapped[str | None] = mapped_column(String(_ID_LENGTH), nullable=True)
    due_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scheduled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    problem: Mapped[str | None] = mapped_column(String(_CODE_LENGTH), nullable=True)
    claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    account_id: Mapped[str | None] = mapped_column(
        String(_ACCOUNT_LENGTH), nullable=True
    )
    content_hash: Mapped[str | None] = mapped_column(
        String(_HASH_LENGTH), nullable=True
    )
    container_id: Mapped[str | None] = mapped_column(
        String(_ACCOUNT_LENGTH), nullable=True
    )
    container_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    pictures_key: Mapped[str | None] = mapped_column(
        String(_HASH_LENGTH), nullable=True, unique=True
    )
    pictures_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    post_id: Mapped[str | None] = mapped_column(String(_ACCOUNT_LENGTH), nullable=True)
    permalink: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class InsurerApprovalModel(Base):
    """One approval of the insurer for one exact content of a carousel.

    ``content_hash`` is of everything that goes out, so a changed text or picture leaves
    it behind. Rows are kept: a new approval is a new row, and one taken back is marked.
    ``proof`` is the insurer's answer as it was sent. It is not loaded with the row.
    """

    __tablename__ = "company_insurer_approvals"

    id: Mapped[str] = mapped_column(String(_ID_LENGTH), primary_key=True)
    carousel_project_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey("carousel_projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(_HASH_LENGTH), nullable=False)
    insurer: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    approver_name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    approver_role: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    approved_on: Mapped[date] = mapped_column(Date, nullable=False)
    recorded_by: Mapped[str] = mapped_column(String(_ID_LENGTH), nullable=False)
    recorded_by_name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    proof: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)
    proof_sha256: Mapped[str] = mapped_column(String(_HASH_LENGTH), nullable=False)
    proof_size: Mapped[int] = mapped_column(Integer, nullable=False)
    proof_kind: Mapped[str] = mapped_column(String(_KIND_LENGTH), nullable=False)
    proof_name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    withdrawn_by: Mapped[str | None] = mapped_column(String(_ID_LENGTH), nullable=True)
    withdrawn_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


__all__ = ["CompanyChannelModel", "CompanyPublicationModel", "InsurerApprovalModel"]
