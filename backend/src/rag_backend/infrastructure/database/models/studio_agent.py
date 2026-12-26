"""SQLAlchemy model of the team members a studio changed.

A studio without rows has the default team.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from rag_backend.infrastructure.database.config import Base

_KEY_LENGTH = 64
_ROLE_LENGTH = 16
_NAME_LENGTH = 40


class StudioAgentModel(Base):
    """One changed member of one studio."""

    __tablename__ = "studio_agents"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    role: Mapped[str] = mapped_column(String(_ROLE_LENGTH), primary_key=True)
    name: Mapped[str] = mapped_column(String(_NAME_LENGTH), nullable=False)
    way_of_working: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


__all__ = ["StudioAgentModel"]
