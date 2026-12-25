"""SQLAlchemy model of how many carousels a company's users created in a day.

The number is kept apart from the carousels, so deleting one does not give it back.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from rag_backend.infrastructure.database.config import Base

_KEY_LENGTH = 64


class CompanyDailyCarouselsModel(Base):
    """One company on one day, in the time zone of the limit."""

    __tablename__ = "company_daily_carousels"

    company_key: Mapped[str] = mapped_column(String(_KEY_LENGTH), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    created: Mapped[int] = mapped_column(Integer, nullable=False)


__all__ = ["CompanyDailyCarouselsModel"]
