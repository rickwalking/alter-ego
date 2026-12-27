"""One carousel at a time, under the lock every driver of a carousel takes.

An approval goes the way of a person's: the same refusals, the version check, the
queued step and the ``in_progress`` mark, all in one transaction.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cached_property

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.domain.constants.carousel_workflow import (
    ERR_RESUME_ALREADY_IN_PROGRESS,
    ERR_RESUME_CAROUSEL_REJECTED,
    REVIEW_ACTION_APPROVE,
)
from rag_backend.domain.constants.optimistic_locking import ERR_VERSION_CONFLICT
from rag_backend.domain.models.carousel_conflict import CarouselConflictError
from rag_backend.modules.autopilot.public import (
    StepCheckConfig,
    StepVerdict,
    check_step,
)
from rag_backend.modules.dashboard_autopilot.application.ports import (
    Checked,
    Desk,
    Verdict,
)
from rag_backend.modules.dashboard_autopilot.constants import Drive, StopReason
from rag_backend.modules.dashboard_autopilot.domain.models import (
    StepMark,
    ensure_approvable,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.carousels import (
    SqlCarousels,
    waiting_carousels,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.open_edits import (
    has_unapplied_edit,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.switch_rows import (
    SqlSwitchRows,
)
from rag_backend.modules.editorial.public import (
    AutomationRun,
    EditorialWorkflowEngine,
    QuietRunStart,
    claim_automation_phase,
)
from rag_backend.modules.generation_queue import (
    AUTOPILOT_REVIEWER,
    WorkflowResumePayload,
    hold_project_drive,
    stage_workflow_resume,
)

_REFUSALS = frozenset({
    ERR_RESUME_ALREADY_IN_PROGRESS,
    ERR_RESUME_CAROUSEL_REJECTED,
    ERR_VERSION_CONFLICT,
})
_VERDICTS = {
    StepVerdict.PASSED: Verdict.PASSED,
    StepVerdict.HELD: Verdict.HELD,
}


def utc_now() -> datetime:
    """The moment written on a switch."""
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class DashboardAutopilotConfig:
    """What the generation worker gives the autopilot."""

    sessions: async_sessionmaker[AsyncSession]
    engine_factory: Callable[[], EditorialWorkflowEngine]
    stale_after_seconds: int
    drive: Drive = Drive.AUTOPILOT


class SqlDesk:
    """The unit of work of one carousel."""

    def __init__(self, session: AsyncSession, config: DashboardAutopilotConfig) -> None:
        self.switches = SqlSwitchRows(session, utc_now, config.drive)
        self.carousels = SqlCarousels(session)
        self._session = session
        self._config = config

    @cached_property
    def _engine(self) -> EditorialWorkflowEngine:
        return self._config.engine_factory()

    async def check(self, project_id: str) -> Checked:
        """Read the checks of the step it waits at. The final review never passes."""
        found = await check_step(
            StepCheckConfig(
                session=self._session,
                engine_factory=lambda: self._engine,
                stale_after_seconds=self._config.stale_after_seconds,
            ),
            project_id,
        )
        return Checked(
            verdict=_VERDICTS.get(found.verdict, Verdict.WAITING),
            mark=StepMark(found.phase, found.lock_version),
            reason=StopReason(found.held_by or StopReason.CHECK_FAILED),
            detail=found.detail,
        )

    async def has_unapplied_edit(self, project_id: str) -> bool:
        """Someone's changes in the editor wait; no more are saved until this ends."""
        return await has_unapplied_edit(self._session, self._engine, project_id)

    async def approve(self, project_id: str, mark: StepMark) -> int | None:
        """Queue the approval of ``mark`` as made by the autopilot."""
        ensure_approvable(mark.phase)
        try:
            claim = await claim_automation_phase(
                AutomationRun(
                    engine=self._engine,
                    session=self._session,
                    project_id=project_id,
                    expected_version=mark.lock_version,
                    action=REVIEW_ACTION_APPROVE,
                    reviewer_id=AUTOPILOT_REVIEWER,
                    mark_in_progress=False,
                )
            )
        except ValueError as refusal:
            if str(refusal) not in _REFUSALS:
                raise
            return None
        payload = WorkflowResumePayload(
            project_id=project_id,
            action=REVIEW_ACTION_APPROVE,
            reviewer_id=AUTOPILOT_REVIEWER,
            project_title=claim.topic,
        )
        if not await stage_workflow_resume(self._session, payload, claim.lock_version):
            return None
        await QuietRunStart(self._engine, self._session).stage(project_id)
        return claim.lock_version

    async def commit(self) -> None:
        """Keep everything of this unit of work."""
        await self._session.commit()

    async def announce(self, project_id: str, phase: str) -> None:
        """Tell the open pages that a step started; after the commit."""
        await QuietRunStart(self._engine, self._session).announce(project_id, phase)


@dataclass(frozen=True)
class SqlDesks:
    """Opens a session and the drive lock per carousel."""

    config: DashboardAutopilotConfig

    async def waiting(self) -> AsyncIterator[str]:
        """The carousels with the switch on that wait at a step."""
        async with self.config.sessions() as session:
            found = await waiting_carousels(session, self.config.drive)
        for project_id in found:
            yield project_id

    @asynccontextmanager
    async def open(self, project_id: str) -> AsyncIterator[Desk | None]:
        """A unit of work, or None while something else drives the carousel.

        What was not committed is rolled back when the session closes.
        """
        async with self.config.sessions() as session, AsyncExitStack() as stack:
            locked = await _lock(stack, session, project_id)
            yield SqlDesk(session, self.config) if locked else None


async def _lock(stack: AsyncExitStack, session: AsyncSession, project_id: str) -> bool:
    """Take the drive lock without waiting; ``stack`` gives it back."""
    try:
        await stack.enter_async_context(hold_project_drive(session, project_id))
    except CarouselConflictError:
        return False
    return True


__all__ = ["DashboardAutopilotConfig", "SqlDesk", "SqlDesks", "utc_now"]
