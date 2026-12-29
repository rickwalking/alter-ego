"""Count what companies use.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.studio_companies.domain.limits import Period, Used

_POSTGRESQL = "postgresql"


@dataclass(frozen=True)
class Places:
    """How many of ``what`` the company ``key`` may use from ``starts_on`` on."""

    key: str
    what: Used
    starts_on: date
    limit: int | None


async def count_one(session: AsyncSession, places: Places) -> bool:
    """Count one more unless the limit is reached; the caller commits.

    One statement checks and counts, so two requests at once cannot both take the
    last place: the second waits for the first one's transaction. What has no limit is
    counted too, so the owner sees it.
    """
    from rag_backend.infrastructure.database.models import CompanyUsageModel as Row

    if places.limit is not None and places.limit < 1:
        return False
    insert = (
        pg_insert if session.get_bind().dialect.name == _POSTGRESQL else sqlite_insert
    )
    statement = (
        insert(Row)
        .values(
            company_key=places.key,
            kind=places.what.value,
            starts_on=places.starts_on,
            used=1,
        )
        .on_conflict_do_update(
            index_elements=[Row.company_key, Row.kind, Row.starts_on],
            set_={"used": Row.used + 1},
            where=None if places.limit is None else Row.used < places.limit,
        )
        .returning(Row.used)
    )
    return await session.scalar(statement) is not None


async def used_in(
    session: AsyncSession, period: Period, keys: Collection[str]
) -> dict[tuple[str, Used], int]:
    """What each company used in the period; a missing entry is nothing."""
    from rag_backend.infrastructure.database.models import CompanyUsageModel as Row

    starts = {period.start(what) for what in Used}
    rows = await session.scalars(
        select(Row).where(Row.company_key.in_(keys), Row.starts_on.in_(starts))
    )
    return {
        (row.company_key, Used(row.kind)): row.used
        for row in rows
        if row.starts_on == period.start(Used(row.kind))
    }


__all__ = ["Places", "count_one", "used_in"]
