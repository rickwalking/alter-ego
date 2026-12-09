"""SQLAlchemy adapter for the site schedule rows."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.autopilot.domain.schedule_ports import DueScheduleQuery
from rag_backend.modules.autopilot.domain.site_schedule_ports import (
    SiteScheduleEntry,
)
from rag_backend.modules.autopilot.infrastructure.site_schedule_models import (
    SitePublishScheduleModel,
)

_M = SitePublishScheduleModel


class SqlSiteScheduleStore:
    """Session-scoped ``SiteScheduleStore``. The caller commits."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, project_id: str) -> datetime | None:
        """The carousel's time, or None."""
        row = await self._session.get(_M, project_id, populate_existing=True)
        return None if row is None else _utc(row.scheduled_at)

    async def put(self, entry: SiteScheduleEntry) -> None:
        """Insert the row, or move the existing one to the new time."""
        row = await self._session.get(_M, entry.project_id)
        if row is None:
            self._session.add(
                _M(
                    carousel_project_id=entry.project_id,
                    scheduled_at=entry.scheduled_at,
                )
            )
        else:
            row.scheduled_at = entry.scheduled_at
        await self._session.flush()

    async def delete(self, project_id: str) -> bool:
        """Delete the row; the rowcount tells whether this caller took it."""
        result = await self._session.execute(
            delete(_M).where(_M.carousel_project_id == project_id)
        )
        await self._session.flush()
        return bool(getattr(result, "rowcount", 0))

    async def due(self, query: DueScheduleQuery) -> list[SiteScheduleEntry]:
        """Due rows, earliest first; rows another tick holds are skipped."""
        result = await self._session.execute(
            select(_M)
            .where(_M.scheduled_at <= query.now)
            .order_by(_M.scheduled_at.asc(), _M.carousel_project_id)
            .limit(query.limit)
            .with_for_update(skip_locked=True)
        )
        return [
            SiteScheduleEntry(
                project_id=row.carousel_project_id,
                scheduled_at=_utc(row.scheduled_at),
            )
            for row in result.scalars().all()
        ]


def _utc(at: datetime) -> datetime:
    """A stored time in UTC; a driver that drops the offset (SQLite) stored UTC."""
    if at.tzinfo is None:
        return at.replace(tzinfo=UTC)
    return at.astimezone(UTC)
