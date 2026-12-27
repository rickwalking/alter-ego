"""What the rows of this module share."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timezone

from sqlalchemy import literal_column
from sqlalchemy.dialects.postgresql import Insert as PgInsert
from sqlalchemy.dialects.sqlite import Insert as SqliteInsert
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.config import Base

_POSTGRESQL = "postgresql"


@dataclass(frozen=True)
class UtcClock:
    """The time of the server."""

    zone: timezone = UTC

    def now(self) -> datetime:
        """Now, in UTC."""
        return datetime.now(self.zone)


def aware(moment: datetime) -> datetime:
    """SQLite gives back naive UTC times."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class NewRow:
    """A row that may exist already."""

    model: type[Base]
    key: Mapping[str, str]
    values: Mapping[str, object]

    async def insert_if_absent(self, session: AsyncSession) -> bool:
        """Whether this call made the row."""
        made: str | None = await session.scalar(
            self
            ._insert(session)
            .on_conflict_do_nothing(index_elements=list(self.key))
            .returning(literal_column("1"))
        )
        return made is not None

    async def put(self, session: AsyncSession) -> None:
        """Make the row, or change the one that is there."""
        await session.execute(
            self._insert(session).on_conflict_do_update(
                index_elements=list(self.key), set_=dict(self.values)
            )
        )

    def _insert(self, session: AsyncSession) -> PgInsert | SqliteInsert:
        values = {**self.key, **self.values}
        if session.get_bind().dialect.name == _POSTGRESQL:
            return PgInsert(self.model).values(**values)
        return SqliteInsert(self.model).values(**values)


__all__ = ["NewRow", "UtcClock", "aware"]
