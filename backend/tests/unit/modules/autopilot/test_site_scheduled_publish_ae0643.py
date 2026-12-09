"""The worker's due sweep of site schedules, the schedule reads and the Telegram card.

Gherkin: tests/features/site_publish_schedule.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import cast
from uuid import uuid4

import pytest

from rag_backend.modules.autopilot.application.site_schedule_reads import (
    ScheduleReadDeps,
    SlotReadDeps,
    StageReadDeps,
    schedulable,
    scheduled_time,
    slot_days,
)
from rag_backend.modules.autopilot.application.site_scheduled_publish import (
    SiteScheduledPublishDeps,
    SiteScheduledPublishSweep,
)
from rag_backend.modules.autopilot.constants import PAYLOAD_REASON, PAYLOAD_STATE
from rag_backend.modules.autopilot.domain.dead_letter import status_body
from rag_backend.modules.autopilot.domain.exceptions import ManualPublishRefusedError
from rag_backend.modules.autopilot.domain.messages import StatusCopy, review_keyboard
from rag_backend.modules.autopilot.domain.models import AutopilotRun, AutopilotRunState
from rag_backend.modules.autopilot.domain.notice_state import state_kind
from rag_backend.modules.autopilot.domain.ports import (
    AutopilotRunRepository,
    CarouselPublishSnapshot,
)
from rag_backend.modules.autopilot.domain.publish import (
    ManualPublishCommand,
    ManualPublishOutcome,
)
from rag_backend.modules.autopilot.domain.recommend import (
    RecommendQuery,
    ScheduleSignals,
    picker_days,
)
from rag_backend.modules.autopilot.domain.schedule_keyboards import scheduled_keyboard
from rag_backend.modules.autopilot.domain.schedule_ports import DueScheduleQuery
from rag_backend.modules.autopilot.domain.site_schedule_ports import (
    SiteScheduleEntry,
)
from rag_backend.modules.autopilot.domain.status_keyboard import status_keyboard
from rag_backend.modules.autopilot.notify_constants import KIND_REVIEW_REOPENED
from rag_backend.modules.autopilot.recovery_constants import ERR_PUBLISH_IN_PROGRESS
from rag_backend.modules.autopilot.schedule_constants import REASON_OWNER_SCHEDULED
from rag_backend.modules.autopilot.site_schedule_constants import (
    KIND_SITE_SCHEDULED,
    KIND_SITE_UNSCHEDULED,
    REASON_SITE_RESCHEDULED,
    REASON_SITE_SCHEDULED,
    REASON_SITE_UNSCHEDULED,
    TEXT_SITE_SCHEDULED,
    TEXT_SITE_UNSCHEDULED,
)
from rag_backend.modules.editorial.public import WORKFLOW_STATUS_APPROVED_FOR_PUBLISH

_S = AutopilotRunState
_PROJECT = "project-1"
_NOW = datetime(2026, 12, 9, 21, 0, tzinfo=UTC)
_CAPTION = "Legenda salva"
_URLS = ("https://example.test/1.png", "https://example.test/2.png")


def _snapshot(
    workflow_status: str = WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
) -> CarouselPublishSnapshot:
    return CarouselPublishSnapshot(
        workflow_status=workflow_status,
        status="completed",
        is_public=False,
        caption=_CAPTION,
        image_urls=_URLS,
        base_url_configured=True,
    )


@dataclass
class _Store:
    rows: dict[str, datetime] = field(default_factory=dict)
    queries: list[DueScheduleQuery] = field(default_factory=list)
    stolen: set[str] = field(default_factory=set)

    async def get(self, project_id: str) -> datetime | None:
        return self.rows.get(project_id)

    async def put(self, entry: SiteScheduleEntry) -> None:
        self.rows[entry.project_id] = entry.scheduled_at

    async def delete(self, project_id: str) -> bool:
        if project_id in self.stolen:
            return False
        return self.rows.pop(project_id, None) is not None

    async def due(self, query: DueScheduleQuery) -> list[SiteScheduleEntry]:
        self.queries.append(query)
        return [
            SiteScheduleEntry(project_id=key, scheduled_at=at)
            for key, at in self.rows.items()
            if at <= query.now
        ]


@dataclass
class _Source:
    snapshots: dict[str, CarouselPublishSnapshot | None]

    async def load(self, project_id: str) -> CarouselPublishSnapshot | None:
        return self.snapshots.get(project_id)


@dataclass
class _Lock:
    locked: list[str] = field(default_factory=list)

    async def lock(self, project_id: str) -> None:
        self.locked.append(project_id)


@dataclass
class _Publisher:
    refuse: bool = False
    commands: list[ManualPublishCommand] = field(default_factory=list)

    async def publish(self, command: ManualPublishCommand) -> ManualPublishOutcome:
        if self.refuse:
            raise ManualPublishRefusedError(ERR_PUBLISH_IN_PROGRESS)
        self.commands.append(command)
        return ManualPublishOutcome(
            status="published", ig_post_id="ig-1", error_message=None
        )


@dataclass
class _Checkpoint:
    commits: int = 0

    async def commit(self) -> None:
        self.commits += 1


@dataclass(frozen=True)
class _Clock:
    at: datetime = _NOW

    def now(self) -> datetime:
        return self.at


@dataclass
class _Tick:
    store: _Store
    source: _Source
    publisher: _Publisher = field(default_factory=_Publisher)
    lock: _Lock = field(default_factory=_Lock)
    checkpoint: _Checkpoint = field(default_factory=_Checkpoint)

    async def run(self) -> int:
        sweep = SiteScheduledPublishSweep(
            SiteScheduledPublishDeps(
                store=self.store,
                source=self.source,
                lock=self.lock,
                publisher=self.publisher,
                checkpoint=self.checkpoint,
                clock=_Clock(),
            )
        )
        return await sweep.tick()


def _due_tick(snapshot: CarouselPublishSnapshot | None = None) -> _Tick:
    return _Tick(
        store=_Store({_PROJECT: _NOW - timedelta(minutes=1)}),
        source=_Source({_PROJECT: snapshot if snapshot else _snapshot()}),
    )


@pytest.mark.unit
class TestSiteScheduledPublishSweep:
    # Scenario: Schedule an approved carousel for a recommended slot
    @pytest.mark.asyncio
    async def test_due_carousel_is_published_with_its_saved_caption(self) -> None:
        tick = _due_tick()
        assert await tick.run() == 1
        assert tick.publisher.commands == [
            ManualPublishCommand(
                project_id=_PROJECT, caption=_CAPTION, image_urls=_URLS
            )
        ]
        assert tick.store.rows == {}
        assert tick.lock.locked == [_PROJECT]
        assert tick.checkpoint.commits == 2
        assert tick.store.queries[0].now == _NOW

    # Scenario: Cancel a schedule
    @pytest.mark.asyncio
    async def test_not_due_is_left_alone(self) -> None:
        later = _NOW + timedelta(minutes=1)
        tick = _Tick(store=_Store({_PROJECT: later}), source=_Source({}))
        assert await tick.run() == 0
        assert tick.store.rows == {_PROJECT: later}
        assert tick.publisher.commands == []

    # Scenario: A carousel withdrawn before its time is not published
    @pytest.mark.asyncio
    async def test_withdrawn_carousel_expires(self) -> None:
        tick = _due_tick(_snapshot(workflow_status="in_review"))
        assert await tick.run() == 0
        assert tick.publisher.commands == []
        assert tick.store.rows == {}

    # Scenario: A carousel withdrawn before its time is not published
    @pytest.mark.asyncio
    async def test_deleted_carousel_expires(self) -> None:
        tick = _Tick(store=_Store({_PROJECT: _NOW}), source=_Source({_PROJECT: None}))
        assert await tick.run() == 0
        assert tick.publisher.commands == []
        assert tick.store.rows == {}

    # Scenario: A schedule fires once
    @pytest.mark.asyncio
    async def test_a_row_taken_by_another_tick_is_skipped(self) -> None:
        tick = _due_tick()
        tick.store.stolen.add(_PROJECT)
        assert await tick.run() == 0
        assert tick.publisher.commands == []

    # Scenario: A schedule fires once
    @pytest.mark.asyncio
    async def test_second_tick_publishes_nothing(self) -> None:
        tick = _due_tick()
        assert await tick.run() == 1
        assert await tick.run() == 0
        assert len(tick.publisher.commands) == 1

    # Scenario: Publish now while scheduled
    @pytest.mark.asyncio
    async def test_refused_publish_drops_the_schedule(self) -> None:
        tick = _due_tick()
        tick.publisher.refuse = True
        assert await tick.run() == 0
        assert tick.store.rows == {}


@dataclass
class _Runs:
    run: AutopilotRun | None

    async def find_by_carousel(self, project_id: str) -> AutopilotRun | None:
        del project_id
        return self.run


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


def _read(run: AutopilotRun | None, store: _Store | None = None) -> ScheduleReadDeps:
    return ScheduleReadDeps(
        runs=cast(AutopilotRunRepository, _Runs(run)), store=store or _Store()
    )


@dataclass
class _Signals:
    loads: int = 0

    async def load(self) -> ScheduleSignals:
        self.loads += 1
        return ScheduleSignals()


@dataclass
class _Reviews:
    open_review: bool

    async def reopened(self, project_id: str) -> bool:
        del project_id
        return self.open_review


def _stage(
    snapshot: CarouselPublishSnapshot | None, *, reopened: bool
) -> StageReadDeps:
    return StageReadDeps(
        carousels=_Source({_PROJECT: snapshot}), reviews=_Reviews(reopened)
    )


@pytest.mark.unit
class TestSchedulable:
    # Scenario: Schedule an approved carousel for a recommended slot
    @pytest.mark.asyncio
    async def test_approved(self) -> None:
        assert await schedulable(_stage(_snapshot(), reopened=False), _PROJECT)

    # Scenario: Schedule a carousel waiting at final review
    @pytest.mark.asyncio
    async def test_waiting_at_final_review(self) -> None:
        deps = _stage(_snapshot(workflow_status="draft"), reopened=True)
        assert await schedulable(deps, _PROJECT)

    # Scenario: Refuse a run that is not waiting for the owner
    @pytest.mark.asyncio
    async def test_before_final_review(self) -> None:
        deps = _stage(_snapshot(workflow_status="draft"), reopened=False)
        assert not await schedulable(deps, _PROJECT)

    # Scenario: Refuse a run that is not waiting for the owner
    @pytest.mark.asyncio
    async def test_missing_carousel(self) -> None:
        assert not await schedulable(_stage(None, reopened=True), _PROJECT)


@pytest.mark.unit
class TestScheduleReads:
    # Scenario: A Telegram schedule shows on the publish page
    @pytest.mark.asyncio
    async def test_scheduled_run_time(self) -> None:
        deps = _read(_run(_S.SCHEDULED, _NOW))
        assert await scheduled_time(deps, _PROJECT) == _NOW

    # Scenario: Cancel a run's schedule from the site
    @pytest.mark.asyncio
    async def test_reopened_run_keeping_its_time_is_not_scheduled(self) -> None:
        deps = _read(_run(_S.AWAITING_OWNER, _NOW))
        assert await scheduled_time(deps, _PROJECT) is None

    # Scenario: Schedule a carousel waiting at final review
    @pytest.mark.asyncio
    async def test_site_row_time(self) -> None:
        deps = _read(None, _Store({_PROJECT: _NOW}))
        assert await scheduled_time(deps, _PROJECT) == _NOW

    # Scenario: The publish page offers recommended days and times
    @pytest.mark.asyncio
    async def test_slot_days(self) -> None:
        signals = _Signals()
        deps = SlotReadDeps(
            runs=cast(AutopilotRunRepository, _Runs(None)),
            signals=signals,
            clock=_Clock(datetime(2026, 12, 9, 12, 0, tzinfo=UTC)),
        )
        days = await slot_days(deps, _PROJECT)
        assert len(days) == 7
        assert days[0].day == date(2026, 12, 9)
        query = RecommendQuery(
            now=deps.clock.now(), pov=False, signals=ScheduleSignals()
        )
        assert [day.starred for day in days] == [
            option.starred for option in picker_days(query)
        ]
        first = days[0].times[0]
        assert first.at > datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
        assert len(first.time) == 5
        assert first.reason
        assert days[0].label.endswith("09/12")
        assert signals.loads == 1


def _payload(state: AutopilotRunState, reason: str) -> dict[str, object]:
    return {PAYLOAD_STATE: state.value, PAYLOAD_REASON: reason}


def _copy(detail: str = "") -> StatusCopy:
    return StatusCopy(
        reason="", link="", permalink="", days_remaining=None, detail=detail
    )


@pytest.mark.unit
class TestTelegramCard:
    # Scenario: Schedule a carousel that has an autopilot run
    @pytest.mark.parametrize("reason", [REASON_SITE_SCHEDULED, REASON_SITE_RESCHEDULED])
    def test_site_schedule_notice(self, reason: str) -> None:
        payload = _payload(_S.SCHEDULED, reason)
        run_id = uuid4()
        assert state_kind(payload) == KIND_SITE_SCHEDULED
        text = status_body(KIND_SITE_SCHEDULED, _copy("Qui 10/12 18:00"))
        assert text == TEXT_SITE_SCHEDULED.format(when="Qui 10/12 18:00")
        keyboard = status_keyboard(KIND_SITE_SCHEDULED, run_id, payload)
        assert keyboard == scheduled_keyboard(run_id)

    # Scenario: Cancel a run's schedule from the site
    def test_site_unschedule_notice(self) -> None:
        payload = _payload(_S.AWAITING_OWNER, REASON_SITE_UNSCHEDULED)
        run_id = uuid4()
        assert state_kind(payload) == KIND_SITE_UNSCHEDULED
        assert status_body(KIND_SITE_UNSCHEDULED, _copy()) == TEXT_SITE_UNSCHEDULED
        keyboard = status_keyboard(KIND_SITE_UNSCHEDULED, run_id, payload)
        assert keyboard == review_keyboard(run_id)

    # Scenario: A Telegram schedule shows on the publish page
    def test_owner_schedule_on_telegram_sends_no_card(self) -> None:
        assert state_kind(_payload(_S.SCHEDULED, REASON_OWNER_SCHEDULED)) is None

    # Scenario: Cancel a run's schedule from the site
    def test_other_kinds_keep_their_keyboards(self) -> None:
        run_id = uuid4()
        assert status_keyboard(KIND_REVIEW_REOPENED, run_id, {}) == review_keyboard(
            run_id
        )
        assert status_keyboard("published", run_id, {}) is None
