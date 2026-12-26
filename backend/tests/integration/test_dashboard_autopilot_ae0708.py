"""The autopilot of the dashboard drives real workflows through the queue.

Gherkin: tests/features/dashboard_autopilot_ae0708.feature
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import delete, insert

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_RESEARCH,
)
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import UserModel
from rag_backend.modules.autopilot.infrastructure.models import (
    AutopilotRunModel,
    TopicCandidateModel,
)
from rag_backend.modules.dashboard_autopilot.constants import (
    AutopilotState,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.domain.models import (
    ApprovalNotAllowedError,
    OwnerAutopilotError,
    StepMark,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.desk import (
    DashboardAutopilotConfig,
    SqlDesk,
)
from rag_backend.modules.generation_queue import (
    AUTOPILOT_REVIEWER,
    WorkflowResumePayload,
    run_turn,
    stage_workflow_resume,
)
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from tests.integration.dashboard_autopilot_support import (
    ME,
    AutopilotWorld,
    autopilot_world,
)
from tests.integration.queue_flow_db_support import on_postgres
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_STEPS = [PHASE_RESEARCH, PHASE_OUTLINE, PHASE_CONTENT, PHASE_DESIGN, PHASE_IMAGES]
_WAITS = "awaiting_human"
_OTHER = {
    "id": "someone-else",
    "email": "other@example.com",
    "full_name": "Other",
    "hashed_password": "hash",
    "role": "editor",
}


def _topic() -> TopicCandidateModel:
    text = dict.fromkeys(
        ("title", "angle", "why_viral", "audience", "niche", "brief"), "Topic"
    )
    return TopicCandidateModel(
        id=uuid4(),
        sources=[],
        score=1,
        signal_hash=uuid4().hex,
        status="approved",
        image_style="editorial",
        **text,
    )


@pytest_asyncio.fixture(loop_scope="function")
async def world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AutopilotWorld]:
    """The personal studio, a company it serves and one made up for the test."""
    add_new_company(monkeypatch, tmp_path)
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{NEW_COMPANY}")
    get_settings.cache_clear()
    async with autopilot_world(tmp_path, monkeypatch) as made:
        yield made
    monkeypatch.undo()
    get_settings.cache_clear()


# Scenario: A carousel that already waited goes on
# Scenario: The autopilot goes on while the checks pass
# Scenario: It always stops at the final review
# Scenario: A company added later has the autopilot
@pytest.mark.parametrize("company", [NEW_COMPANY, TEST_COMPANY, None])
async def test_a_carousel_of_any_studio_goes_from_research_to_the_final_review(
    world: AutopilotWorld, tmp_path: Path, company: str | None
) -> None:
    project_id = await world.carousel(company)
    if company is None:
        await world.illustrate(project_id, tmp_path / "slide.jpg")
    assert await world.look() == 0
    await world.turn(project_id)

    for step in _STEPS:
        row = await world.row(project_id)
        assert (row.current_phase, row.phase_status) == (step, _WAITS)
        assert await world.look() == 1, await world.view(project_id)
        assert (await world.row(project_id)).phase_status == "in_progress"
        assert await world.look() == 0
        assert (await world.view(project_id)).state is AutopilotState.ON
        assert await world.work() == 1

    ended = await world.row(project_id)
    assert (ended.current_phase, ended.phase_status) == (PHASE_FINAL_REVIEW, _WAITS)
    assert (await world.view(project_id)).state is AutopilotState.FINAL_REVIEW
    assert [await world.look() for _look in range(3)] == [0, 0, 0]
    after = await world.row(project_id)
    assert after.lock_version == ended.lock_version
    assert after.workflow_status == ended.workflow_status
    assert after.is_public is False
    runs = await world.queued()
    assert len(runs) == len(_STEPS)
    assert {run.payload["reviewer_id"] for run in runs} == {AUTOPILOT_REVIEWER}
    assert {run.payload["action"] for run in runs} == {"approve"}


# Scenario: It stops when a check fails
async def test_a_missing_picture_stops_it(
    world: AutopilotWorld, tmp_path: Path
) -> None:
    project_id = await world.carousel(None)
    await world.illustrate(project_id, tmp_path / "slide.jpg")
    world.writer.pictures.clear()
    await world.turn(project_id)
    for _step in _STEPS[:-1]:
        assert (await world.look(), await world.work()) == (1, 1)
    assert await world.look() == 0
    assert (await world.view(project_id)).reason is StopReason.IMAGES


# Scenario: The final review is refused to the autopilot everywhere
async def test_the_final_review_cannot_be_approved_by_hand_either(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    await world.change(project_id, current_phase=PHASE_FINAL_REVIEW)
    config = DashboardAutopilotConfig(
        sessions=get_session_maker(),
        engine_factory=lambda: world.service,
        stale_after_seconds=180,
    )
    async with get_session_maker()() as session:
        with pytest.raises(ApprovalNotAllowedError):
            await SqlDesk(session, config).approve(
                project_id, StepMark(PHASE_FINAL_REVIEW, 1)
            )
    assert await world.queued() == []


# Scenario: It stops when a check fails
# Scenario: A held step is not tried again
async def test_a_low_voice_score_stops_it_and_a_person_gets_it_going(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    world.writer.score = 41
    while await world.look():
        await world.work()

    shown = await world.view(project_id)
    assert (shown.state, shown.reason, shown.detail) == (
        AutopilotState.STOPPED,
        StopReason.VOICE_SCORE,
        "41",
    )
    row = await world.row(project_id)
    assert (row.current_phase, row.phase_status) == (PHASE_CONTENT, _WAITS)
    queued = len(await world.queued())
    assert await world.look() == 0
    assert len(await world.queued()) == queued
    assert world.writer.wrote.count(PHASE_CONTENT) == 1


# Scenario: It stops when a check fails
async def test_a_step_that_broke_shows_that_it_broke(world: AutopilotWorld) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    world.writer.fails_at = PHASE_OUTLINE
    assert await world.look() == 1
    await world.work()
    shown = await world.view(project_id)
    assert shown.state is AutopilotState.STOPPED
    assert shown.reason is StopReason.STEP_FAILED
    assert await world.look() == 0


# Scenario: A step that came back waits for a person
async def test_a_step_that_came_back_is_not_approved_again(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    assert await world.look() == 1
    async with get_session_maker()() as session:
        await session.execute(delete(GenerationRunModel))
        await session.commit()
    await world.change(project_id, phase_status=_WAITS)
    assert await world.look() == 0
    assert (await world.view(project_id)).reason is StopReason.CAME_BACK
    await world.turn(project_id)
    assert await world.look() == 1


# Scenario: Switching it off
async def test_switched_off_during_a_step_the_step_ends_and_waits(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    assert await world.look() == 1
    await world.turn(project_id, is_on=False)
    assert await world.work() == 1
    row = await world.row(project_id)
    assert (row.current_phase, row.phase_status) == (PHASE_OUTLINE, _WAITS)
    assert await world.look() == 0
    assert (await world.view(project_id)).state is AutopilotState.OFF


# Scenario: A step never starts twice
async def test_two_workers_queue_one_approval(world: AutopilotWorld) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)
    if on_postgres():
        looks = await asyncio.gather(*(world.look() for _worker in range(4)))
    else:
        looks = [await world.look() for _worker in range(4)]
    assert sum(looks) == 1
    assert len(await world.queued()) == 1
    assert await world.work() == 1
    assert world.writer.wrote.count(PHASE_OUTLINE) == 1


# Scenario: A step never starts twice
async def test_a_worker_that_dies_before_its_commit_leaves_nothing(
    world: AutopilotWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await world.turn(project_id)

    async def _dies(_desk: SqlDesk) -> None:
        raise RuntimeError

    before = (await world.row(project_id)).lock_version
    with monkeypatch.context() as patched:
        patched.setattr(SqlDesk, "commit", _dies)
        assert await world.look() == 0
    row = await world.row(project_id)
    assert (row.lock_version, row.phase_status) == (before, _WAITS)
    assert await world.queued() == []
    assert await world.look() == 1


# Scenario: Someone else was asked to review
async def test_a_carousel_with_its_own_reviewer_waits_for_them(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    async with get_session_maker()() as session:
        await session.execute(insert(UserModel).values(**_OTHER))
        await session.commit()
    await world.change(project_id, assigned_reviewer_id=_OTHER["id"])
    await world.turn(project_id)
    assert await world.look() == 0
    assert (await world.view(project_id)).reason is StopReason.OTHER_REVIEWER
    await world.turn(project_id, user=str(_OTHER["id"]))
    assert await world.look() == 1


# Scenario: The owner's autopilot keeps its carousels
async def test_a_carousel_of_the_owners_autopilot_is_never_driven_here(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(None)
    await world.turn(project_id)
    async with get_session_maker()() as session:
        topic = _topic()
        session.add(topic)
        await session.flush()
        session.add(
            AutopilotRunModel(
                id=uuid4(),
                topic_candidate_id=topic.id,
                carousel_project_id=project_id,
                state="generating",
                telegram_message_ids={},
            )
        )
        await session.commit()

    assert await world.look() == 0
    assert await world.queued() == []
    assert (await world.view(project_id)).state is AutopilotState.OWNER
    with pytest.raises(OwnerAutopilotError):
        await world.turn(project_id)


# Scenario: The line of a company still counts
async def test_an_approved_step_waits_behind_its_own_company(
    world: AutopilotWorld,
) -> None:
    first = await world.carousel(TEST_COMPANY)
    second = await world.carousel(TEST_COMPANY)
    async with get_session_maker()() as session:
        by_a_person = WorkflowResumePayload(
            project_id=first, action="approve", reviewer_id=ME
        )
        assert await stage_workflow_resume(session, by_a_person, 2)
        await session.commit()
    await world.turn(second)
    assert await world.look() == 1
    async with get_session_maker()() as session:
        assert (await run_turn(session, second)).ahead == 1
