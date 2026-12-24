"""SQLAlchemy model of the company a user works for.

A user without a row belongs to the installation itself. The row is written with the
user and never changed. Deleting the user removes it.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from rag_backend.infrastructure.database.config import Base

_ID_LENGTH = 36
_KEY_LENGTH = 64


class UserCompanyModel(Base):
    """One user of a company."""

    __tablename__ = "user_companies"

    user_id: Mapped[str] = mapped_column(
        String(_ID_LENGTH),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


__all__ = ["UserCompanyModel"]
