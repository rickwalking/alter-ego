"""The switches and the studio defaults, as rows.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.dashboard_autopilot.constants import (
    DETAIL_MAX_CHARS,
    Drive,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.domain.models import (
    StepMark,
    Stop,
    Switch,
    Turn,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import (
        CarouselAutopilotModel,
        CarouselPictureStartModel,
        StudioAutopilotDefaultModel,
    )
    from rag_backend.infrastructure.database.models.dashboard_autopilot import (
        StepApprovals,
    )

    SwitchModel = type[CarouselAutopilotModel] | type[CarouselPictureStartModel]

_POSTGRESQL = "postgresql"
_NOTHING_HAPPENED: Mapping[str, None] = {
    "stop_reason": None,
    "stop_detail": None,
    "stop_phase": None,
    "stop_version": None,
    "stopped_at": None,
}
_NOTHING_APPROVED: Mapping[str, None] = {
    "approved_phase": None,
    "approved_version": None,
    "approved_at": None,
}


def switch_table(drive: Drive) -> SwitchModel:
    """The table that keeps the switches of ``drive``."""
    from rag_backend.infrastructure.database.models import (
        CarouselAutopilotModel,
        CarouselPictureStartModel,
    )

    if drive is Drive.PICTURES:
        return CarouselPictureStartModel
    return CarouselAutopilotModel


@dataclass(frozen=True)
class SqlSwitchRows:
    """Reads and writes the switches of one drive; the caller commits."""

    session: AsyncSession
    now: Callable[[], datetime]
    drive: Drive = Drive.AUTOPILOT

    async def read(self, project_id: str) -> Switch:
        """The switch; off when nobody ever touched it."""
        return await self._load(project_id, lock=False)

    async def hold(self, project_id: str) -> Switch:
        """The switch, locked until the caller's transaction ends."""
        return await self._load(project_id, lock=True)

    async def turn(self, project_id: str, turn: Turn) -> None:
        """Set the switch and forget why it stopped and what it approved."""
        values = {
            "is_on": turn.is_on,
            "set_by": turn.user_id,
            "set_at": self.now(),
            **_NOTHING_HAPPENED,
            **_NOTHING_APPROVED,
        }
        upsert = _Upsert(switch_table(self.drive), {"project_id": project_id}, values)
        await upsert.run(self.session)

    async def stopped(self, project_id: str, stop: Stop) -> None:
        """Keep why the autopilot stopped."""
        await self._change(
            project_id,
            {
                "stop_reason": stop.reason.value,
                "stop_detail": stop.detail[:DETAIL_MAX_CHARS],
                "stop_phase": stop.at.phase,
                "stop_version": stop.at.lock_version,
                "stopped_at": self.now(),
            },
        )

    async def approved(self, project_id: str, mark: StepMark) -> None:
        """Keep the last step it approved and forget the stop before it."""
        await self._change(
            project_id,
            {
                **_NOTHING_HAPPENED,
                "approved_phase": mark.phase,
                "approved_version": mark.lock_version,
                "approved_at": self.now(),
            },
        )

    async def _load(self, project_id: str, *, lock: bool) -> Switch:
        table = switch_table(self.drive)
        query = (
            select(table)
            .where(table.project_id == project_id)
            .execution_options(populate_existing=True)
        )
        row = await self.session.scalar(query.with_for_update() if lock else query)
        return Switch() if row is None else _switch(row)

    async def _change(self, project_id: str, values: Mapping[str, object]) -> None:
        table = switch_table(self.drive)
        await self.session.execute(
            update(table).where(table.project_id == project_id).values(**values)
        )


@dataclass(frozen=True)
class SqlStudioDefaults:
    """Reads and writes ``studio_autopilot_defaults``; the caller commits."""

    session: AsyncSession
    now: Callable[[], datetime]

    async def is_on(self, company_key: str) -> bool:
        """Off until someone turns it on."""
        from rag_backend.infrastructure.database.models import (
            StudioAutopilotDefaultModel,
        )

        found = await self.session.scalar(
            select(StudioAutopilotDefaultModel.is_on).where(
                StudioAutopilotDefaultModel.company_key == company_key
            )
        )
        return bool(found)

    async def turn(self, company_key: str, turn: Turn) -> None:
        """Set the default."""
        from rag_backend.infrastructure.database.models import (
            StudioAutopilotDefaultModel,
        )

        values = {"is_on": turn.is_on, "set_by": turn.user_id, "set_at": self.now()}
        upsert = _Upsert(
            StudioAutopilotDefaultModel, {"company_key": company_key}, values
        )
        await upsert.run(self.session)


@dataclass(frozen=True)
class _Upsert:
    """A row to store; the last save wins when two arrive together."""

    model: SwitchModel | type[StudioAutopilotDefaultModel]
    key: Mapping[str, str]
    values: Mapping[str, object]

    async def run(self, session: AsyncSession) -> None:
        """Insert the row or change the one that is there."""
        postgres = session.get_bind().dialect.name == _POSTGRESQL
        insert = pg_insert if postgres else sqlite_insert
        await session.execute(
            insert(self.model)
            .values(**self.key, **self.values)
            .on_conflict_do_update(
                index_elements=list(self.key), set_=dict(self.values)
            )
        )


def _switch(row: StepApprovals) -> Switch:
    return Switch(
        is_on=row.is_on,
        set_by=row.set_by,
        stop=_stop(row),
        approved=_mark(row.approved_phase, row.approved_version),
    )


def _stop(row: StepApprovals) -> Stop | None:
    at = _mark(row.stop_phase, row.stop_version)
    if at is None or row.stop_reason is None:
        return None
    return Stop(reason=StopReason(row.stop_reason), at=at, detail=row.stop_detail or "")


def _mark(phase: str | None, version: int | None) -> StepMark | None:
    if phase is None or version is None:
        return None
    return StepMark(phase, version)


__all__ = ["SqlStudioDefaults", "SqlSwitchRows", "switch_table"]
