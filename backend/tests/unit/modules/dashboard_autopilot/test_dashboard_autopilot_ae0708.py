"""What the autopilot of the dashboard decides, without a database.

Gherkin: tests/features/dashboard_autopilot_ae0708.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace

import pytest

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_PUBLISHED,
    PHASE_RESEARCH,
)
from rag_backend.modules.autopilot.domain.gate import (
    GateSnapshot,
    ImageFact,
    QualityViolation,
    ResearchSourceFact,
)
from rag_backend.modules.autopilot.domain.policy import decide
from rag_backend.modules.autopilot.step_check import (
    HeldBy,
    StepVerdict,
    step_check,
)
from rag_backend.modules.dashboard_autopilot.application.drive import AutopilotDrive
from rag_backend.modules.dashboard_autopilot.application.ports import (
    Checked,
    Verdict,
)
from rag_backend.modules.dashboard_autopilot.constants import (
    APPROVABLE_PHASES,
    AutopilotState,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.domain.models import (
    ApprovalNotAllowedError,
    CarouselStep,
    StepMark,
    Stop,
    Switch,
    Turn,
    ensure_approvable,
    view_of,
)

_ID = "carousel"
_ME = "me"
_AWAITING = "awaiting_human"
_BLOCKED = "presentation_validation_blocked"
_JPEG = ImageFact(present=True, is_jpeg=True, width=10, height=10)
_SOURCE = ResearchSourceFact(content="text", summary="", key_points=())
_GOOD = GateSnapshot(
    phase=PHASE_CONTENT,
    phase_status=_AWAITING,
    lock_version=3,
    sources=(_SOURCE,) * 5,
    outline_count=7,
    slides_total=7,
    persona_score=90.0,
    forbidden_hits=(),
    presentation_blockers=(),
    images=(_JPEG,),
    revisions_used=0,
    stale=False,
    hero_images_total=1,
)


@dataclass
class _World:
    """One carousel, its switch and everything the autopilot did with it."""

    phase: str = PHASE_CONTENT
    status: str = _AWAITING
    version: int = 3
    switch: Switch = field(default_factory=lambda: Switch(is_on=True, set_by=_ME))
    checked: Checked | None = None
    reviewer: str | None = None
    owners: bool = False
    busy: bool = False
    driven: bool = False
    refused: bool = False
    archived: bool = False
    edited: bool = False
    asked: list[str] = field(default_factory=list)
    commits: int = 0

    @property
    def switches(self) -> _World:
        return self

    @property
    def carousels(self) -> _World:
        return self

    @property
    def mark(self) -> StepMark:
        return StepMark(self.phase, self.version)

    async def waiting(self) -> AsyncIterator[str]:
        yield _ID

    @asynccontextmanager
    async def open(self, project_id: str) -> AsyncIterator[_World | None]:
        assert project_id == _ID
        yield None if self.driven else self

    async def hold(self, _id: str) -> Switch:
        return self.switch

    async def read(self, _id: str) -> Switch:
        return self.switch

    async def turn(self, _id: str, turn: Turn) -> None:
        self.switch = Switch(is_on=turn.is_on, set_by=turn.user_id)

    async def stopped(self, _id: str, stop: Stop) -> None:
        self.switch = replace(self.switch, stop=stop)

    async def approved(self, _id: str, mark: StepMark) -> None:
        self.switch = replace(self.switch, stop=None, approved=mark)

    async def step(self, _id: str) -> CarouselStep | None:
        return CarouselStep(
            mark=self.mark,
            status=self.status,
            assigned_reviewer=self.reviewer,
            is_archived=self.archived,
        )

    async def is_owners(self, _id: str) -> bool:
        return self.owners

    async def is_busy(self, _id: str) -> bool:
        return self.busy

    async def check(self, _id: str) -> Checked:
        self.asked.append("check")
        return self.checked or Checked(verdict=Verdict.PASSED, mark=self.mark)

    async def has_unapplied_edit(self, _id: str) -> bool:
        return self.edited

    async def approve(self, _id: str, mark: StepMark) -> int | None:
        if self.refused:
            return None
        self.asked.append(f"approve:{mark.phase}")
        self.version += 1
        return self.version

    async def commit(self) -> None:
        self.commits += 1

    async def announce(self, _id: str, phase: str) -> None:
        self.asked.append(f"announce:{phase}")

    async def scan(self) -> int:
        return await AutopilotDrive(self).run_once()


# Scenario: The autopilot goes on while the checks pass
@pytest.mark.parametrize("phase", sorted(APPROVABLE_PHASES))
async def test_a_step_that_passes_is_approved(phase: str) -> None:
    world = _World(phase=phase)
    assert await world.scan() == 1
    assert world.asked == ["check", f"approve:{phase}", f"announce:{phase}"]
    assert world.switch.approved == StepMark(phase, 4)
    assert world.commits == 1


# Scenario: It always stops at the final review
@pytest.mark.parametrize("phase", [PHASE_FINAL_REVIEW, PHASE_PUBLISHED, "brief", ""])
async def test_other_steps_are_never_looked_at(phase: str) -> None:
    world = _World(phase=phase)
    assert await world.scan() == 0
    assert world.asked == []


# Scenario: The final review is refused to the autopilot everywhere
@pytest.mark.parametrize("phase", [PHASE_FINAL_REVIEW, PHASE_PUBLISHED, ""])
def test_no_step_of_a_person_can_be_approved(phase: str) -> None:
    with pytest.raises(ApprovalNotAllowedError):
        ensure_approvable(phase)


# Scenario: It stops when a check fails
# Scenario: A held step is not tried again
async def test_a_held_step_stops_once_until_a_person_acts() -> None:
    world = _World()
    held = Checked(
        verdict=Verdict.HELD,
        mark=world.mark,
        reason=StopReason.VOICE_SCORE,
        detail="62",
    )
    world.checked = held
    for _look in range(3):
        assert await world.scan() == 0
    assert world.asked == ["check"]
    shown = view_of(world.switch, await _step(world))
    assert (shown.state, shown.reason, shown.detail) == (
        AutopilotState.STOPPED,
        StopReason.VOICE_SCORE,
        "62",
    )

    world.version += 1
    world.checked = None
    assert view_of(world.switch, await _step(world)).state is AutopilotState.ON
    assert await world.scan() == 1


# Scenario: A step that came back waits for a person
async def test_the_same_step_is_not_approved_twice_in_a_row() -> None:
    world = _World()
    assert await world.scan() == 1
    assert await world.scan() == 0
    assert world.switch.stop is not None
    assert world.switch.stop.reason is StopReason.CAME_BACK
    assert world.asked.count(f"approve:{PHASE_CONTENT}") == 1


# Scenario: Changes in the editor are not skipped
async def test_an_edit_that_was_not_applied_is_waited_for() -> None:
    world = _World(edited=True)
    for _look in range(3):
        assert await world.scan() == 0
    shown = view_of(world.switch, await _step(world))
    assert (shown.state, shown.reason) == (
        AutopilotState.STOPPED,
        StopReason.UNAPPLIED_EDIT,
    )
    assert world.commits == 1
    world.edited = False
    assert await world.scan() == 1
    assert world.switch.stop is None


# Scenario: Someone else was asked to review
async def test_a_step_of_another_reviewer_is_theirs() -> None:
    world = _World(reviewer="someone")
    assert await world.scan() == 0
    assert world.switch.stop is not None
    assert world.switch.stop.reason is StopReason.OTHER_REVIEWER
    assert await _World(reviewer=_ME).scan() == 1


# Scenario: Switching it off
# Scenario: An archived carousel is left alone
# Scenario: The owner's autopilot keeps its carousels
# Scenario: A step never starts twice
@pytest.mark.parametrize(
    "world",
    [
        _World(switch=Switch(is_on=False, set_by=_ME)),
        _World(status="in_progress"),
        _World(owners=True),
        _World(busy=True),
        _World(driven=True),
        _World(refused=True),
        _World(archived=True),
        _World(
            checked=Checked(verdict=Verdict.WAITING, mark=StepMark(PHASE_CONTENT, 3))
        ),
        _World(checked=Checked(verdict=Verdict.PASSED, mark=StepMark(PHASE_DESIGN, 3))),
    ],
    ids=[
        "off",
        "running",
        "owner",
        "busy",
        "driven",
        "refused",
        "archived",
        "wait",
        "moved",
    ],
)
async def test_a_step_that_is_not_its_own_is_left_alone(world: _World) -> None:
    before = world.switch
    assert await world.scan() == 0
    assert world.switch == before
    assert world.commits == 0


async def test_one_broken_carousel_does_not_stop_the_others() -> None:
    class _Broken(_World):
        async def check(self, _id: str) -> Checked:
            raise RuntimeError

    assert await _Broken().scan() == 0


async def _step(world: _World) -> CarouselStep:
    step = await world.step(_ID)
    assert step is not None
    return step


@pytest.mark.parametrize(
    ("phase", "status", "state", "reason"),
    [
        (PHASE_RESEARCH, "in_progress", AutopilotState.ON, None),
        (PHASE_RESEARCH, _AWAITING, AutopilotState.ON, None),
        (PHASE_FINAL_REVIEW, _AWAITING, AutopilotState.FINAL_REVIEW, None),
        (PHASE_FINAL_REVIEW, "approved", AutopilotState.FINISHED, None),
        (PHASE_PUBLISHED, "approved", AutopilotState.FINISHED, None),
        (PHASE_IMAGES, "failed", AutopilotState.STOPPED, StopReason.STEP_FAILED),
        (PHASE_CONTENT, "rejected", AutopilotState.STOPPED, StopReason.REJECTED),
    ],
)
async def test_what_the_switch_shows(
    phase: str, status: str, state: AutopilotState, reason: StopReason | None
) -> None:
    shown = view_of(
        Switch(is_on=True), CarouselStep(mark=StepMark(phase, 1), status=status)
    )
    assert (shown.state, shown.reason) == (state, reason)


# Scenario: It stops when a check fails
@pytest.mark.parametrize(
    ("snapshot", "held_by", "detail"),
    [
        (replace(_GOOD, persona_score=62.5), HeldBy.VOICE_SCORE, "62.5"),
        (replace(_GOOD, forbidden_hits=("a", "b")), HeldBy.BLOCKED_PHRASE, "a, b"),
        (
            replace(
                _GOOD,
                quality_violations=(
                    QualityViolation(rule="long", slide_index=5),
                    QualityViolation(rule="long", slide_index=2),
                    QualityViolation(rule="deck"),
                ),
            ),
            HeldBy.QUALITY,
            "2, 5",
        ),
        (replace(_GOOD, pending_rescores=(1,)), HeldBy.VOICE_NOT_SCORED, ""),
        (replace(_GOOD, pov=True, persona_score=None), HeldBy.VOICE_NOT_SCORED, ""),
        (replace(_GOOD, engine_blocker="unheard_of"), HeldBy.OTHER, ""),
        (replace(_GOOD, engine_blocker=_BLOCKED), HeldBy.QUALITY, ""),
        (
            replace(_GOOD, phase=PHASE_DESIGN, engine_blocker=_BLOCKED),
            HeldBy.QUALITY,
            "",
        ),
        (
            replace(_GOOD, phase=PHASE_IMAGES, engine_blocker=_BLOCKED),
            HeldBy.QUALITY,
            "",
        ),
        (replace(_GOOD, phase=PHASE_RESEARCH, sources=()), HeldBy.RESEARCH, ""),
        (replace(_GOOD, phase=PHASE_RESEARCH, off_topic=True), HeldBy.OFF_TOPIC, ""),
        (
            replace(_GOOD, phase=PHASE_RESEARCH, unread_link=True),
            HeldBy.UNREAD_LINK,
            "",
        ),
        (
            replace(_GOOD, phase=PHASE_RESEARCH, unread_link=True, sources=()),
            HeldBy.UNREAD_LINK,
            "",
        ),
        (replace(_GOOD, phase=PHASE_OUTLINE, outline_count=1), HeldBy.OUTLINE, ""),
        (
            replace(_GOOD, phase=PHASE_DESIGN, presentation_blockers=("x",)),
            HeldBy.DESIGN,
            "",
        ),
        (replace(_GOOD, phase=PHASE_IMAGES, images=()), HeldBy.IMAGES, ""),
        (replace(_GOOD, phase_status="failed"), HeldBy.STEP_FAILED, ""),
        (replace(_GOOD, parked=True, parked_overdue=True), HeldBy.OTHER, ""),
    ],
)
@pytest.mark.parametrize("revised", [0, 9])
def test_every_failed_check_holds_the_step(
    snapshot: GateSnapshot, held_by: HeldBy, detail: str, revised: int
) -> None:
    read = replace(snapshot, revisions_used=revised)
    found = step_check(read, decide(read))
    assert (found.verdict, found.held_by, found.detail) == (
        StepVerdict.HELD,
        held_by,
        detail,
    )
    assert StopReason(held_by.value)


@pytest.mark.parametrize("phase", sorted(APPROVABLE_PHASES))
def test_a_good_step_passes(phase: str) -> None:
    read = replace(_GOOD, phase=phase)
    assert step_check(read, decide(read)).verdict is StepVerdict.PASSED


# Scenario: It always stops at the final review
@pytest.mark.parametrize("status", [_AWAITING, "approved", "failed"])
def test_the_final_review_never_passes(status: str) -> None:
    read = replace(_GOOD, phase=PHASE_FINAL_REVIEW, phase_status=status)
    assert step_check(read, decide(read)).verdict is StepVerdict.FINAL_REVIEW


def test_a_step_that_runs_waits() -> None:
    read = replace(_GOOD, phase_status="in_progress")
    assert step_check(read, decide(read)).verdict is StepVerdict.WAITING
