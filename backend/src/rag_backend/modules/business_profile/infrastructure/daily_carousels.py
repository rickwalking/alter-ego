"""Count the carousels a company's users create in a day.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

_POSTGRESQL = "postgresql"


@dataclass(frozen=True)
class DailyPlaces:
    """The carousels the company ``key`` may create on ``day``."""

    key: str
    day: date
    limit: int


async def count_one(session: AsyncSession, places: DailyPlaces) -> bool:
    """Count one more carousel unless the limit is reached; the caller commits.

    One statement checks and counts, so two requests at once cannot both take the
    last place: the second waits for the first one's transaction.
    """
    from rag_backend.infrastructure.database.models import CompanyDailyCarouselsModel

    if places.limit < 1:
        return False
    insert = (
        pg_insert if session.get_bind().dialect.name == _POSTGRESQL else sqlite_insert
    )
    created = CompanyDailyCarouselsModel.created
    statement = (
        insert(CompanyDailyCarouselsModel)
        .values(company_key=places.key, day=places.day, created=1)
        .on_conflict_do_update(
            index_elements=[
                CompanyDailyCarouselsModel.company_key,
                CompanyDailyCarouselsModel.day,
            ],
            set_={"created": created + 1},
            where=created < places.limit,
        )
        .returning(created)
    )
    return await session.scalar(statement) is not None


__all__ = ["DailyPlaces", "count_one"]
