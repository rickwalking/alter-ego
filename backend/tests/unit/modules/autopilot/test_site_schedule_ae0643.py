"""Schedule, move and cancel an Instagram publish from the publish page.

Gherkin: tests/features/site_publish_schedule.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta, timezone
from typing import cast
from uuid import uuid4

import pytest

from rag_backend.modules.autopilot.application.owner_approval import (
    FinalReviewApproval,
)
from rag_backend.modules.autopilot.application.site_schedule import (
    SiteSchedule,
    SiteScheduleCommand,
    SiteScheduleDeps,
)
from rag_backend.modules.autopilot.domain.gate import ResumeStatus
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.ports import AutopilotRunRepository
from rag_backend.modules.autopilot.domain.schedule import when_label
from rag_backend.modules.autopilot.domain.schedule_ports import DueScheduleQuery
from rag_backend.modules.autopilot.domain.site_schedule_ports import (
    SiteScheduleEntry,
)
from rag_backend.modules.autopilot.domain.state_machine import assert_allowed
from rag_backend.modules.autopilot.recovery_constants import REASON_APPROVE_REFUSED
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
_PROJECT = "project-1"
_NOW = datetime(2026, 12, 9, 15, 0, tzinfo=UTC)
_TOMORROW_18 = datetime(2026, 12, 10, 21, 0, tzinfo=UTC)


def _run(state: AutopilotRunState, at: datetime | None = None) -> AutopilotRun:
    return AutopilotRun(
        run_id=uuid4(),
        topic_candidate_id=uuid4(),
        carousel_project_id=_PROJECT,
        state=state,
        state_reason=None,
        publish_attempts=0,
        telegram_message_ids=(),
        ig_container_id=None,
        ig_post_id=None,
        ig_permalink=None,
        scheduled_at=at,
    )


@dataclass
class _Runs:
    """``seen`` is what a read returns when another writer moved the run since."""

    run: AutopilotRun | None
    commands: list[TransitionCommand] = field(default_factory=list)
    seen: AutopilotRun | None = None

    async def find_by_carousel(self, project_id: str) -> AutopilotRun | None:
        del project_id
        return self.seen or self.run

    async def transition(self, command: TransitionCommand) -> bool:
        if self.run is None or self.run.state is not command.expected:
            return False
        self.commands.append(command)
        self.run = replace(
            self.run, state=command.new, scheduled_at=command.scheduled_at
        )
        return True


@dataclass
class _Approval:
    status: ResumeStatus = ResumeStatus.APPLIED
    calls: list[str] = field(default_factory=list)
    approved: bool = True

    async def is_approved(self, project_id: str) -> bool:
        assert project_id == _PROJECT
        return self.approved

    async def approve(self, run: AutopilotRun) -> ResumeStatus:
        self.calls.append(f"approve:{run.carousel_project_id}")
        return self.status

    async def approve_project(self, project_id: str) -> ResumeStatus:
        self.calls.append(f"approve_project:{project_id}")
        return self.status


@dataclass
class _Store:
    rows: dict[str, datetime] = field(default_factory=dict)

    async def get(self, project_id: str) -> datetime | None:
        return self.rows.get(project_id)

    async def put(self, entry: SiteScheduleEntry) -> None:
        self.rows[entry.project_id] = entry.scheduled_at

    async def delete(self, project_id: str) -> bool:
        return self.rows.pop(project_id, None) is not None

    async def due(self, query: DueScheduleQuery) -> list[SiteScheduleEntry]:
        return [
            SiteScheduleEntry(project_id=key, scheduled_at=at)
            for key, at in sorted(self.rows.items(), key=lambda item: item[1])
            if at <= query.now
        ][: query.limit]


@dataclass(frozen=True)
class _Clock:
    at: datetime = _NOW

    def now(self) -> datetime:
        return self.at


@dataclass
class _World:
    runs: _Runs
    approval: _Approval = field(default_factory=_Approval)
    store: _Store = field(default_factory=_Store)

    def service(self) -> SiteSchedule:
        return SiteSchedule(
            SiteScheduleDeps(
                runs=cast(AutopilotRunRepository, self.runs),
                approval=cast(FinalReviewApproval, self.approval),
                store=self.store,
                clock=_Clock(),
            )
        )


def _command(at: datetime = _TOMORROW_18) -> SiteScheduleCommand:
    return SiteScheduleCommand(project_id=_PROJECT, at=at)


@pytest.mark.unit
class TestScheduleWithoutRun:
    # Scenario: Schedule a carousel waiting at final review
    @pytest.mark.asyncio
    async def test_approves_and_stores_the_time(self) -> None:
        world = _World(runs=_Runs(run=None))
        result = await world.service().schedule(_command())
        assert result.status == STATUS_SCHEDULED
        assert result.scheduled_at == _TOMORROW_18
        assert world.store.rows == {_PROJECT: _TOMORROW_18}
        assert world.approval.calls == [f"approve_project:{_PROJECT}"]

    # Scenario: Schedule a carousel waiting at final review
    @pytest.mark.asyncio
    async def test_brasilia_offset_is_stored_in_utc(self) -> None:
        local = _TOMORROW_18.astimezone(timezone(timedelta(hours=-3)))
        world = _World(runs=_Runs(run=None))
        result = await world.service().schedule(_command(local))
        stored = world.store.rows[_PROJECT]
        assert stored == _TOMORROW_18
        assert stored.utcoffset() == timedelta(0)
        assert result.scheduled_at is not None
        assert result.scheduled_at.utcoffset() == timedelta(0)

    # Scenario: Reschedule a scheduled carousel
    @pytest.mark.asyncio
    async def test_moves_an_existing_time(self) -> None:
        later = _TOMORROW_18 + timedelta(days=1)
        world = _World(runs=_Runs(run=None), store=_Store({_PROJECT: _TOMORROW_18}))
        await world.service().schedule(_command(later))
        assert world.store.rows == {_PROJECT: later}

    # Scenario: A refused final-review approve keeps the review open
    @pytest.mark.asyncio
    async def test_refused_approve_stores_nothing(self) -> None:
        world = _World(
            runs=_Runs(run=None),
            approval=_Approval(status=ResumeStatus.VERSION_CONFLICT),
        )
        result = await world.service().schedule(_command())
        assert result.status == STATUS_APPROVE_REFUSED
        assert result.scheduled_at is None
        assert world.store.rows == {}


@pytest.mark.unit
class TestRefusedTimes:
    # Scenario: Refuse a time in the past
    @pytest.mark.asyncio
    async def test_past_time(self) -> None:
        world = _World(runs=_Runs(run=None))
        result = await world.service().schedule(_command(_NOW - timedelta(minutes=1)))
        assert result.status == STATUS_TIME_PAST
        assert world.store.rows == {}
        assert world.approval.calls == []

    # Scenario: Refuse a time in the past
    @pytest.mark.asyncio
    async def test_now_is_past(self) -> None:
        world = _World(runs=_Runs(run=None))
        result = await world.service().schedule(_command(_NOW))
        assert result.status == STATUS_TIME_PAST

    # Scenario: Refuse a time more than 30 days ahead
    @pytest.mark.asyncio
    async def test_too_far(self) -> None:
        runs = _Runs(run=_run(_S.AWAITING_OWNER))
        world = _World(runs=runs)
        result = await world.service().schedule(_command(_NOW + timedelta(days=31)))
        assert result.status == STATUS_TIME_TOO_FAR
        assert runs.commands == []


@pytest.mark.unit
class TestScheduleWithRun:
    # Scenario: Schedule a carousel that has an autopilot run
    @pytest.mark.asyncio
    async def test_awaiting_run_is_scheduled_then_approved(self) -> None:
        runs = _Runs(run=_run(_S.AWAITING_OWNER))
        world = _World(runs=runs)
        result = await world.service().schedule(_command())
        assert result.status == STATUS_SCHEDULED
        (command,) = runs.commands
        assert (command.expected, command.new) == (_S.AWAITING_OWNER, _S.SCHEDULED)
        assert command.reason == REASON_SITE_SCHEDULED
        assert command.scheduled_at == _TOMORROW_18
        assert command.detail == when_label(_TOMORROW_18)
        assert world.approval.calls == [f"approve:{_PROJECT}"]
        assert world.store.rows == {}

    # Scenario: Reschedule a scheduled carousel
    @pytest.mark.asyncio
    async def test_scheduled_run_moves_without_a_new_approve(self) -> None:
        later = _TOMORROW_18 + timedelta(hours=3)
        runs = _Runs(run=_run(_S.SCHEDULED, _TOMORROW_18))
        world = _World(runs=runs)
        result = await world.service().schedule(_command(later))
        assert result.status == STATUS_SCHEDULED
        (command,) = runs.commands
        assert (command.expected, command.new) == (_S.SCHEDULED, _S.SCHEDULED)
        assert command.reason == REASON_SITE_RESCHEDULED
        assert command.scheduled_at == later
        assert world.approval.calls == []

    # Scenario: A refused final-review approve keeps the review open
    @pytest.mark.asyncio
    async def test_refused_approve_reopens_the_review(self) -> None:
        runs = _Runs(run=_run(_S.AWAITING_OWNER))
        world = _World(
            runs=runs, approval=_Approval(status=ResumeStatus.RENDER_PENDING)
        )
        result = await world.service().schedule(_command())
        assert result.status == STATUS_APPROVE_REFUSED
        assert [(c.expected, c.new, c.reason) for c in runs.commands] == [
            (_S.AWAITING_OWNER, _S.SCHEDULED, REASON_SITE_SCHEDULED),
            (_S.SCHEDULED, _S.AWAITING_OWNER, REASON_APPROVE_REFUSED),
        ]

    # Scenario: Refuse a run that is not waiting for the owner
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "state",
        [_S.GENERATING, _S.REWORKING, _S.PUBLISHING, _S.PUBLISHED, _S.REJECTED],
    )
    async def test_other_states_are_refused(self, state: AutopilotRunState) -> None:
        runs = _Runs(run=_run(state))
        world = _World(runs=runs)
        result = await world.service().schedule(_command())
        assert result.status == STATUS_NOT_ALLOWED
        assert runs.commands == []
        assert world.approval.calls == []

    # Scenario: Schedule an approved carousel whose run ended without a post
    @pytest.mark.asyncio
    @pytest.mark.parametrize("state", [_S.EXPIRED, _S.PUBLISH_FAILED])
    async def test_an_ended_run_is_scheduled(self, state: AutopilotRunState) -> None:
        runs = _Runs(run=_run(state))
        world = _World(runs=runs)
        result = await world.service().schedule(_command())
        assert result.status == STATUS_SCHEDULED
        assert result.scheduled_at == _TOMORROW_18
        (command,) = runs.commands
        assert_allowed(command.pair())
        assert (command.expected, command.new) == (state, _S.SCHEDULED)
        assert command.reason == REASON_SITE_SCHEDULED
        assert world.approval.calls == []

    # Scenario: A run that ended is not scheduled without the approval
    @pytest.mark.asyncio
    async def test_an_ended_run_needs_the_approval(self) -> None:
        runs = _Runs(run=_run(_S.EXPIRED))
        world = _World(runs=runs, approval=_Approval(approved=False))
        result = await world.service().schedule(_command())
        assert result.status == STATUS_NOT_ALLOWED
        assert runs.commands == []

    # Scenario: Schedule an approved carousel whose run ended without a post
    @pytest.mark.asyncio
    async def test_a_run_with_a_post_is_not_scheduled_again(self) -> None:
        runs = _Runs(run=replace(_run(_S.PUBLISH_FAILED), ig_post_id="IG_1"))
        result = await _World(runs=runs).service().schedule(_command())
        assert result.status == STATUS_NOT_ALLOWED
        assert runs.commands == []

    # Scenario: Schedule an approved carousel whose run ended without a post
    @pytest.mark.asyncio
    async def test_an_ended_run_moved_meanwhile_is_refused(self) -> None:
        stale = _run(_S.PUBLISH_FAILED)
        runs = _Runs(run=replace(stale, state=_S.PUBLISHING), seen=stale)
        result = await _World(runs=runs).service().schedule(_command())
        assert result.status == STATUS_NOT_ALLOWED

    # Scenario: Refuse a run that is not waiting for the owner
    @pytest.mark.asyncio
    async def test_lost_compare_and_set_is_refused(self) -> None:
        stale = _run(_S.AWAITING_OWNER)
        runs = _Runs(run=replace(stale, state=_S.PUBLISHING), seen=stale)
        world = _World(runs=runs)
        result = await world.service().schedule(_command())
        assert result.status == STATUS_NOT_ALLOWED
        assert world.approval.calls == []

    # Scenario: Refuse a run that is not waiting for the owner
    @pytest.mark.asyncio
    async def test_lost_reschedule_is_refused(self) -> None:
        stale = _run(_S.SCHEDULED, _TOMORROW_18)
        runs = _Runs(run=replace(stale, state=_S.PUBLISHING), seen=stale)
        result = await _World(runs=runs).service().schedule(_command())
        assert result.status == STATUS_NOT_ALLOWED


@pytest.mark.unit
class TestUnschedule:
    # Scenario: Cancel a schedule
    @pytest.mark.asyncio
    async def test_without_run_drops_the_row(self) -> None:
        world = _World(runs=_Runs(run=None), store=_Store({_PROJECT: _TOMORROW_18}))
        result = await world.service().unschedule(_PROJECT)
        assert result.status == STATUS_UNSCHEDULED
        assert world.store.rows == {}

    # Scenario: Cancel when nothing is scheduled
    @pytest.mark.asyncio
    async def test_without_run_nothing_scheduled(self) -> None:
        world = _World(runs=_Runs(run=None))
        result = await world.service().unschedule(_PROJECT)
        assert result.status == STATUS_NOT_SCHEDULED

    # Scenario: Cancel a run's schedule from the site
    @pytest.mark.asyncio
    async def test_scheduled_run_waits_for_the_owner_again(self) -> None:
        runs = _Runs(run=_run(_S.SCHEDULED, _TOMORROW_18))
        result = await _World(runs=runs).service().unschedule(_PROJECT)
        assert result.status == STATUS_UNSCHEDULED
        (command,) = runs.commands
        assert (command.expected, command.new) == (_S.SCHEDULED, _S.AWAITING_OWNER)
        assert command.reason == REASON_SITE_UNSCHEDULED

    # Scenario: Cancel when nothing is scheduled
    @pytest.mark.asyncio
    async def test_run_not_scheduled(self) -> None:
        runs = _Runs(run=_run(_S.AWAITING_OWNER))
        result = await _World(runs=runs).service().unschedule(_PROJECT)
        assert result.status == STATUS_NOT_SCHEDULED
        assert runs.commands == []
