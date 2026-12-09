"""Ports for the site schedule of carousels without an autopilot run. No frameworks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from rag_backend.modules.autopilot.domain.publish import (
    ManualPublishCommand,
    ManualPublishOutcome,
)
from rag_backend.modules.autopilot.domain.schedule_ports import DueScheduleQuery


@dataclass(frozen=True, kw_only=True)
class SiteScheduleEntry:
    """A carousel and the time it is due."""

    project_id: str
    scheduled_at: datetime


@dataclass(frozen=True, kw_only=True)
class SiteScheduleResult:
    """``status`` is ``scheduled`` / ``unscheduled`` or the refusal code."""

    status: str
    scheduled_at: datetime | None = None


class SiteScheduleStore(Protocol):
    """The site schedule rows, on the caller's session."""

    async def get(self, project_id: str) -> datetime | None:
        """The carousel's time, or None when it is not scheduled."""
        ...

    async def put(self, entry: SiteScheduleEntry) -> None:
        """Insert or move the carousel's time."""
        ...

    async def delete(self, project_id: str) -> bool:
        """Drop the carousel's time. False when there was none (already taken)."""
        ...

    async def due(self, query: DueScheduleQuery) -> list[SiteScheduleEntry]:
        """Rows at or before ``query.now``, earliest first, capped by the limit."""
        ...


class ManualPublisher(Protocol):
    """The owner route's idempotent Instagram publish."""

    async def publish(self, command: ManualPublishCommand) -> ManualPublishOutcome:
        """Publish once; raises ``ManualPublishRefusedError`` before any Graph call."""
        ...
