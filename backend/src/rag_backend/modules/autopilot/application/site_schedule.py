"""Schedule, move or cancel an Instagram publish from the dashboard publish page.

Same rules as the Telegram "Agendar": scheduling approves the final review now and
releases nothing; the due tick publishes a carousel still approved then, or
expires it. A carousel with an autopilot run is scheduled through the run (claim
``scheduled`` first, then approve; a refused approve reopens the review), so the
Telegram card and the site show the same time. A carousel without a run gets a
site schedule row. A run that expired or failed to post is scheduled too, when its
carousel is approved. Every run move is a compare-and-set.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from rag_backend.modules.autopilot.application.owner_approval import (
    FinalReviewApproval,
)
from rag_backend.modules.autopilot.application.schedule_steps import (
    SCHEDULE_REFUSED_STEP,
)
from rag_backend.modules.autopilot.domain.gate import ResumeStatus
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.ports import AutopilotRunRepository, Clock
from rag_backend.modules.autopilot.domain.schedule import check_choice, when_label
from rag_backend.modules.autopilot.domain.site_schedule_ports import (
    SiteScheduleEntry,
    SiteScheduleResult,
    SiteScheduleStore,
)
from rag_backend.modules.autopilot.schedule_constants import (
    ERR_TIME_PAST,
    ERR_TIME_TOO_FAR,
)
from rag_backend.modules.autopilot.site_schedule_constants import (
    REASON_SITE_RESCHEDULED,
    REASON_SITE_SCHEDULED,
    REASON_SITE_UNSCHEDULED,
    STATUS_APPROVE_REFUSED,
    STATUS_NOT_ALLOWED,
    STATUS_NOT_SCHEDULED,
    STATUS_SCHEDULED,
    STATUS_TIME_PAST,
    STATUS_TIME_TOO_FAR,
    STATUS_UNSCHEDULED,
)

_S = AutopilotRunState
_TIME_STATUS: dict[str, str] = {
    ERR_TIME_PAST: STATUS_TIME_PAST,
    ERR_TIME_TOO_FAR: STATUS_TIME_TOO_FAR,
}


@dataclass(frozen=True, kw_only=True)
class SiteScheduleDeps:
    """The runs, the final-review approval, the site rows and the clock."""

    runs: AutopilotRunRepository
    approval: FinalReviewApproval
    store: SiteScheduleStore
    clock: Clock


@dataclass(frozen=True, kw_only=True)
class SiteScheduleCommand:
    """Schedule ``project_id`` at ``at`` (timezone-aware)."""

    project_id: str
    at: datetime


_RunHandler = Callable[[AutopilotRun, datetime], Awaitable[SiteScheduleResult]]


class SiteSchedule:
    """The publish page's schedule actions for one request."""

    def __init__(self, deps: SiteScheduleDeps) -> None:
        self._deps = deps

    async def schedule(self, command: SiteScheduleCommand) -> SiteScheduleResult:
        """Schedule or move; a past or too-far time is refused before anything moves.

        The time is kept in UTC whatever offset the page sent.
        """
        command = replace(command, at=command.at.astimezone(UTC))
        error = check_choice(command.at, self._deps.clock.now())
        if error is not None:
            return SiteScheduleResult(status=_TIME_STATUS[error])
        run = await self._deps.runs.find_by_carousel(command.project_id)
        if run is None:
            return await self._schedule_project(command)
        handlers: dict[_S, _RunHandler] = {
            _S.AWAITING_OWNER: self._schedule_run,
            _S.SCHEDULED: self._reschedule_run,
            _S.EXPIRED: self._schedule_approved,
            _S.PUBLISH_FAILED: self._schedule_approved,
        }
        handler = handlers.get(run.state)
        if handler is None:
            return SiteScheduleResult(status=STATUS_NOT_ALLOWED)
        return await handler(run, command.at)

    async def unschedule(self, project_id: str) -> SiteScheduleResult:
        """Cancel: the run waits for the owner again, or the site row is dropped."""
        run = await self._deps.runs.find_by_carousel(project_id)
        if run is None:
            dropped = await self._deps.store.delete(project_id)
            return _unscheduled(done=dropped)
        moved = await self._deps.runs.transition(
            TransitionCommand(
                run_id=run.run_id,
                expected=_S.SCHEDULED,
                new=_S.AWAITING_OWNER,
                reason=REASON_SITE_UNSCHEDULED,
            )
        )
        return _unscheduled(done=moved)

    async def _schedule_project(
        self, command: SiteScheduleCommand
    ) -> SiteScheduleResult:
        """No run: approve the final review, then store the time."""
        status = await self._deps.approval.approve_project(command.project_id)
        if status is not ResumeStatus.APPLIED:
            return SiteScheduleResult(status=STATUS_APPROVE_REFUSED)
        await self._deps.store.put(
            SiteScheduleEntry(project_id=command.project_id, scheduled_at=command.at)
        )
        return _scheduled(command.at)

    async def _schedule_run(
        self, run: AutopilotRun, at: datetime
    ) -> SiteScheduleResult:
        """Claim ``scheduled`` first, then approve; a refusal reopens the review."""
        if not await self._move(run, _S.AWAITING_OWNER, at):
            return SiteScheduleResult(status=STATUS_NOT_ALLOWED)
        status = await self._deps.approval.approve(run)
        if status is ResumeStatus.APPLIED:
            return _scheduled(at)
        await self._deps.runs.transition(
            TransitionCommand(
                run_id=run.run_id,
                expected=SCHEDULE_REFUSED_STEP.expected,
                new=SCHEDULE_REFUSED_STEP.new,
                reason=SCHEDULE_REFUSED_STEP.reason,
            )
        )
        return SiteScheduleResult(status=STATUS_APPROVE_REFUSED)

    async def _schedule_approved(
        self, run: AutopilotRun, at: datetime
    ) -> SiteScheduleResult:
        """A run that ended without a post, of a carousel that is approved."""
        approved = await self._deps.approval.is_approved(run.carousel_project_id or "")
        if run.ig_post_id or not approved:
            return SiteScheduleResult(status=STATUS_NOT_ALLOWED)
        if not await self._move(run, run.state, at):
            return SiteScheduleResult(status=STATUS_NOT_ALLOWED)
        return _scheduled(at)

    async def _reschedule_run(
        self, run: AutopilotRun, at: datetime
    ) -> SiteScheduleResult:
        """``scheduled -> scheduled`` with the new time."""
        if not await self._move(run, _S.SCHEDULED, at):
            return SiteScheduleResult(status=STATUS_NOT_ALLOWED)
        return _scheduled(at)

    async def _move(
        self, run: AutopilotRun, expected: AutopilotRunState, at: datetime
    ) -> bool:
        reason = (
            REASON_SITE_RESCHEDULED
            if expected is _S.SCHEDULED
            else REASON_SITE_SCHEDULED
        )
        return await self._deps.runs.transition(
            TransitionCommand(
                run_id=run.run_id,
                expected=expected,
                new=_S.SCHEDULED,
                reason=reason,
                scheduled_at=at,
                detail=when_label(at),
            )
        )


def _scheduled(at: datetime) -> SiteScheduleResult:
    return SiteScheduleResult(status=STATUS_SCHEDULED, scheduled_at=at)


def _unscheduled(*, done: bool) -> SiteScheduleResult:
    return SiteScheduleResult(
        status=STATUS_UNSCHEDULED if done else STATUS_NOT_SCHEDULED
    )


__all__ = [
    "SiteSchedule",
    "SiteScheduleCommand",
    "SiteScheduleDeps",
    "SiteScheduleResult",
]
