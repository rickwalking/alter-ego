"""The pictures start by themselves in real workflows.

Gherkin: tests/features/slides_step_ae0742.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
)
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot.infrastructure.models import (
    AutopilotRunModel,
    TopicCandidateModel,
)
from rag_backend.modules.dashboard_autopilot import (
    PictureStart,
    PictureStartView,
    read_picture_start,
    start_pictures_by_itself,
)
from rag_backend.modules.dashboard_autopilot.constants import StopReason
from rag_backend.modules.generation_queue import (
    WorkflowResumePayload,
    stage_workflow_resume,
)
from tests.integration.dashboard_autopilot_support import (
    ME,
    AutopilotWorld,
    autopilot_world,
)
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import (
    new_project,
    review_state,
    slide_rows,
    stored_rows,
)
from tests.support.slide_editor_pages import HEADING

pytestmark = pytest.mark.integration

_WAITS = "awaiting_human"
_TOPIC_TEXTS = ("title", "angle", "why_viral", "audience", "niche", "brief")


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


async def _mark(project_id: str) -> None:
    async with get_session_maker()() as session:
        await start_pictures_by_itself(session, project_id, ME)
        await session.commit()


async def _start(project_id: str) -> PictureStartView:
    async with get_session_maker()() as session:
        return await read_picture_start(session, project_id)


async def _with_texts(world: AutopilotWorld, company: str | None) -> str:
    """A carousel whose texts were just written and wait, with the autopilot off."""
    project_id = await world.carousel(company)
    await world.turn(project_id)
    while (await world.row(project_id)).current_phase != PHASE_CONTENT:
        assert (await world.look(), await world.work()) == (1, 1)
    await world.turn(project_id, is_on=False)
    return project_id


async def _place(world: AutopilotWorld, project_id: str) -> tuple[str, str]:
    row = await world.row(project_id)
    return row.current_phase, row.phase_status


# Scenario: The pictures start by themselves
# Scenario: Only the texts and the design go on by themselves
@pytest.mark.parametrize("company", [NEW_COMPANY, TEST_COMPANY, None])
async def test_the_pictures_are_made_without_the_autopilot(
    world: AutopilotWorld, company: str | None
) -> None:
    project_id = await _with_texts(world, company)
    await _mark(project_id)
    assert (await _start(project_id)).start is PictureStart.BY_ITSELF

    for step in (PHASE_CONTENT, PHASE_DESIGN):
        assert await _place(world, project_id) == (step, _WAITS)
        assert (await world.look(), await world.work()) == (1, 1)

    assert await _place(world, project_id) == (PHASE_IMAGES, _WAITS)
    assert world.writer.wrote.count(PHASE_IMAGES) == 1
    assert [await world.look() for _look in range(3)] == [0, 0, 0]
    assert await _place(world, project_id) == (PHASE_IMAGES, _WAITS)


# Scenario: Only the texts and the design go on by themselves
async def test_the_steps_before_the_texts_wait_for_a_person(
    world: AutopilotWorld,
) -> None:
    project_id = await world.carousel(TEST_COMPANY)
    await _mark(project_id)
    assert await world.look() == 0
    await world.change(project_id, current_phase=PHASE_FINAL_REVIEW)
    assert await world.look() == 0
    assert await world.queued() == []


# Scenario: An older carousel waits to be asked
async def test_an_older_carousel_waits_to_be_asked(world: AutopilotWorld) -> None:
    project_id = await _with_texts(world, TEST_COMPANY)
    before = len(await world.queued())
    assert await world.look() == 0
    assert len(await world.queued()) == before
    assert (await _start(project_id)).start is PictureStart.ASKED


# Scenario: A check holds the pictures
async def test_a_check_holds_the_pictures_until_somebody_acts(
    world: AutopilotWorld,
) -> None:
    world.writer.score = 41
    project_id = await _with_texts(world, TEST_COMPANY)
    await _mark(project_id)
    assert [await world.look(), await world.look()] == [0, 0]
    shown = await _start(project_id)
    assert (shown.start, shown.reason, shown.detail) == (
        PictureStart.HELD,
        StopReason.VOICE_SCORE,
        "41",
    )
    assert PHASE_IMAGES not in world.writer.wrote


# Scenario: The owner's autopilot keeps its carousels
async def test_the_owners_carousels_are_left_alone(world: AutopilotWorld) -> None:
    project_id = await _with_texts(world, None)
    await _mark(project_id)
    texts = dict.fromkeys(_TOPIC_TEXTS, "Topic")
    async with get_session_maker()() as session:
        topic = TopicCandidateModel(
            id=uuid4(),
            sources=[],
            score=1,
            signal_hash=uuid4().hex,
            status="approved",
            image_style="editorial",
            **texts,
        )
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
    assert await _place(world, project_id) == (PHASE_CONTENT, _WAITS)


# Scenario: The one approval takes the edits along
async def test_edits_approved_with_the_pictures_reach_the_final_review(
    world: AutopilotWorld,
) -> None:
    world.writer.texts = review_state(TEST_COMPANY)["localized_slides"]
    project_id = await _with_texts(world, TEST_COMPANY)
    async with get_session_maker()() as session:
        for row in slide_rows(new_project(TEST_COMPANY)):
            row.project_id = (await world.row(project_id)).id
            await PostgresCarouselRepository(session).create_slide(row)
        await session.commit()
    await _mark(project_id)
    while await world.look():
        await world.work()
    assert await _place(world, project_id) == (PHASE_IMAGES, _WAITS)

    state = await world.service.get_workflow_state(project_id)
    edited = dict(state["localized_slides"][2])
    edited["presentation_pt"] = {**edited["presentation_pt"], "heading": HEADING}
    edited = {
        key: edited[key]
        for key in ("slide_index", "slide_type", "presentation_pt", "presentation_en")
    }
    approval = WorkflowResumePayload(
        project_id=project_id,
        action="approve",
        reviewer_id=ME,
        structured_feedback={"edited_localized_slides": [edited]},
    )
    version = (await world.row(project_id)).lock_version
    async with get_session_maker()() as session:
        assert await stage_workflow_resume(session, approval, version)
        await session.commit()
    assert await world.work() == 1

    assert await _place(world, project_id) == (PHASE_FINAL_REVIEW, _WAITS)
    after = await world.service.get_workflow_state(project_id)
    headings = [
        each["presentation_pt"]["heading"] for each in after["localized_slides"]
    ]
    assert headings[2] == HEADING
    rows = await stored_rows(project_id)
    assert [row.heading for row in rows] == headings
