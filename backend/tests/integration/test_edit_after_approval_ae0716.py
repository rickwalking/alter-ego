"""A changed text takes back the approval that was given to another one.

Gherkin: tests/features/edit_after_approval_ae0716.feature
"""

from __future__ import annotations

import pytest
from sqlalchemy import update

from rag_backend.application.services.carousel.carousel_repair_service import (
    CarouselRepairDeps,
    CarouselRepairService,
    RepairCarouselCommand,
    RepairResult,
)
from rag_backend.application.services.carousel.carousel_slide_edit_service import (
    CarouselSlideEditDeps,
    CarouselSlideEditService,
    SlideEditCommand,
    SlideEditResult,
)
from rag_backend.application.services.carousel.cover_switch_guard import (
    ReopenRefusedError,
)
from rag_backend.application.services.carousel.editorial_workflow_resume_runner import (
    BackgroundResumeParams,
    detect_resume_stuck,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    REVIEW_ACTION_APPROVE,
)
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselSlideModel
from rag_backend.modules.editorial.public import (
    CheckpointEngineReopener,
    CheckpointReopener,
)
from tests.integration.dashboard_autopilot_support import ME
from tests.integration.final_review_support import (
    APPROVED,
    CLEAR,
    UNCLEAR,
    ReviewWorld,
    final_status,
    review,
    slide_saying,
)
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import stored_rows
from tests.support.text_review import StillCheckpoint, text_review

__all__ = ["review"]

pytestmark = pytest.mark.integration
_DRAFT_MARKS = f"## PT\n**Heading:** Quem recebe\n**Body:** {CLEAR}"


async def _approved(
    world: ReviewWorld, company: str | None, *, rubric: bool = True
) -> None:
    """An approved carousel whose files exist."""
    await world.open(company, CLEAR, rubric=rubric)
    await world.to_final_review()
    assert final_status(await world.approve()) == APPROVED
    await world.world.change(world.project_id, status="completed")


async def _edit(
    world: ReviewWorld,
    slide: dict[str, object],
    checkpoint: CheckpointReopener | None = None,
) -> SlideEditResult:
    """Change the finished slide, as the editor and the publish page do."""
    row = await world.world.row(world.project_id)
    reopener = checkpoint or CheckpointEngineReopener(world.world.checkpoints)
    async with get_session_maker()() as session:
        service = CarouselSlideEditService(
            CarouselSlideEditDeps(
                db=session,
                workflow_service=world.world.service,
                repo=PostgresCarouselRepository(session),
                text_review=text_review(session, reopener),
            )
        )
        return await service.edit(
            SlideEditCommand(
                project_id=world.project_id,
                phase_status=str(row.phase_status),
                lock_version=row.lock_version,
                policy_version=None,
                actor_user_id=ME,
                edited_slides=[slide],
            )
        )


async def _repair(world: ReviewWorld) -> RepairResult:
    """Repair the finished slides, as the publish page does."""
    row = await world.world.row(world.project_id)
    async with get_session_maker()() as session:
        reopener = CheckpointEngineReopener(world.world.checkpoints)
        service = CarouselRepairService(
            CarouselRepairDeps(
                db=session,
                workflow_service=world.world.service,
                repo=PostgresCarouselRepository(session),
                text_review=text_review(session, reopener),
            )
        )
        return await service.repair(
            RepairCarouselCommand(
                project_id=world.project_id,
                status=str(row.status),
                phase_status=str(row.phase_status),
                lock_version=row.lock_version,
                policy_version=None,
                actor_user_id=ME,
            )
        )


async def _shown(world: ReviewWorld) -> tuple[str, str]:
    row = await world.world.row(world.project_id)
    return str(row.phase_status), str(row.workflow_status)


# Scenario: A changed text takes the approval back
# Scenario: The new text is scored by the next approval
# Scenario: An approval held by the scores is not a failure
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_a_changed_text_needs_another_approval(
    review: ReviewWorld, company: str
) -> None:
    await _approved(review, company)

    result = await _edit(review, slide_saying(UNCLEAR))

    assert result.approval_withdrawn
    assert result.checkpoint_updated
    assert await _shown(review) == ("awaiting_human", "draft")
    state = await review.state()
    assert final_status(state) == ("awaiting_human", "draft")
    assert state["current_phase"] == PHASE_FINAL_REVIEW
    assert state["rubric_scores"] == {}
    assert len(review.judge.read) == 1

    held = await review.approve()
    assert final_status(held) == ("awaiting_human", "draft")
    assert review.judge.read[-1].content.endswith(UNCLEAR)
    params = BackgroundResumeParams(
        project_id=review.project_id,
        action=REVIEW_ACTION_APPROVE,
        feedback=None,
        project_title="Seguro de vida",
        structured_feedback=None,
        reviewer_id=ME,
    )
    assert not detect_resume_stuck(params, PHASE_FINAL_REVIEW, dict(held))
    assert detect_resume_stuck(
        params, PHASE_FINAL_REVIEW, {**held, "rubric_scores": {}}
    )

    again = await _edit(review, slide_saying(CLEAR))
    assert not again.approval_withdrawn
    assert final_status(await review.approve()) == APPROVED


# Scenario: A repaired text is the one its review shows
async def test_a_repaired_text_is_shown_and_scored(review: ReviewWorld) -> None:
    await _approved(review, TEST_COMPANY)
    async with get_session_maker()() as session:
        await session.execute(
            update(CarouselSlideModel)
            .where(CarouselSlideModel.project_id == review.project_id)
            .values(body=_DRAFT_MARKS)
        )
        await session.commit()

    result = await _repair(review)

    assert result.approval_withdrawn
    assert result.checkpoint_updated
    assert await _shown(review) == ("awaiting_human", "draft")
    state = await review.state()
    assert final_status(state) == ("awaiting_human", "draft")
    assert state["current_phase"] == PHASE_FINAL_REVIEW
    assert state["rubric_scores"] == {}
    [stored] = await stored_rows(review.project_id)
    [shown] = state["localized_slides"]
    assert shown["presentation_pt"]["body"] == stored.body
    assert "## PT" not in stored.body


# Scenario: A change that nobody scores keeps the approval
async def test_a_size_or_the_english_text_keeps_the_approval(
    review: ReviewWorld,
) -> None:
    await _approved(review, TEST_COMPANY)
    slide = slide_saying(CLEAR)
    english = {"slide_type": "content", "heading": "Who gets it", "body": "Half."}
    changed = {
        **slide,
        "presentation_en": english,
        "text_sizes": {"pt": {"body": 1}},
    }
    assert not (await _edit(review, changed)).approval_withdrawn
    assert await _shown(review) == APPROVED
    assert final_status(await review.state()) == APPROVED


# Scenario: Other carousels keep their approval
@pytest.mark.parametrize(("company", "rubric"), [(TEST_COMPANY, False), (None, True)])
async def test_other_carousels_keep_their_approval(
    review: ReviewWorld, company: str | None, rubric: bool
) -> None:
    await _approved(review, company, rubric=rubric)
    assert not (await _edit(review, slide_saying(UNCLEAR))).approval_withdrawn
    assert await _shown(review) == APPROVED
    assert final_status(await review.state()) == APPROVED


# Scenario: An approval that cannot be taken back keeps the text
@pytest.mark.parametrize("public", [True, False])
async def test_a_text_that_must_stay_is_not_changed(
    review: ReviewWorld, public: bool
) -> None:
    await _approved(review, TEST_COMPANY)
    await review.world.change(review.project_id, is_public=public)
    before = await stored_rows(review.project_id)

    with pytest.raises(ReopenRefusedError) as refused:
        await _edit(review, slide_saying(UNCLEAR), StillCheckpoint(reopens=False))

    expected = "carousel_published" if public else "review_not_reopened"
    assert refused.value.reason == expected
    assert await stored_rows(review.project_id) == before
    assert await _shown(review) == APPROVED
    assert final_status(await review.state()) == APPROVED
