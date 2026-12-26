"""A company's final approval waits for the scores of its saved text.

Gherkin: tests/features/final_score_hold_ae0705.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy import update

from rag_backend.api.routes.carousels.editorial_workflow_routes_validate import (
    _ResumeGateContext,
    validate_resume_workflow_gates,
)
from rag_backend.api.schemas.carousel_workflow import EditorialWorkflowResumeRequest
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.carousel_rubric_scoring import build_rubric_evaluation
from rag_backend.domain.constants.carousel_rubric import (
    ERR_RUBRIC_SCORE_TOO_LOW,
    STATE_KEY_NOT_SCORED,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_FINAL_REVIEW,
    REVIEW_ACTION_APPROVE,
)
from rag_backend.domain.models import CarouselSlide
from rag_backend.domain.models.carousel_rubric import (
    CarouselRubricEvaluation,
    JudgedCriterion,
    RubricJudgeRequest,
)
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import CarouselSlideModel
from rag_backend.infrastructure.database.models.persona_rubric import (
    QualityRubricModel,
)
from rag_backend.modules.autopilot.bootstrap_site_publish import (
    EditorialBuild,
    editorial_driver,
)
from rag_backend.modules.autopilot.domain.gate import ResumeCommand, ResumeStatus
from tests.integration.dashboard_autopilot_support import (
    ME,
    AutopilotWorld,
    autopilot_world,
)
from tests.support.new_company import NEW_COMPANY, add_new_company
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration

_CLEAR = "Metade do capital vai ao cônjuge."
_UNCLEAR = "O capital observa a ordem de vocação."
_CRITERION = {
    "id": "clarity",
    "name": "Clareza",
    "description": "Uma ideia por slide",
    "weight": 1.0,
    "evaluation_method": "ai_auto",
    "min_threshold": 0.7,
    "scoring_scale": "0-100",
    "prompt_template": "",
}


@dataclass
class StandInJudge:
    """Scores a text below the minimum while it has the unclear sentence."""

    fails: bool = False
    read: list[RubricJudgeRequest] = field(default_factory=list)

    async def score(self, request: RubricJudgeRequest) -> CarouselRubricEvaluation:
        """The evaluation of the text, naming slide 2 when it is low."""
        self.read.append(request)
        if self.fails:
            raise ValueError("invalid_json")
        low = _UNCLEAR in request.content
        answer = JudgedCriterion("clarity", 60 if low else 90, "", (2,) if low else ())
        return build_rubric_evaluation(request.rubric, [answer])


def _slide(body: str) -> dict[str, object]:
    copy = {"slide_type": "content", "heading": "Quem recebe", "body": body}
    return {
        "slide_index": 2,
        "slide_type": "content",
        "presentation_pt": copy,
        "presentation_en": {**copy, "heading": "Who receives", "body": "Half."},
    }


@dataclass
class ReviewWorld:
    """One carousel driven through the real workflow, approval by approval."""

    world: AutopilotWorld
    judge: StandInJudge
    project_id: str = ""

    async def open(
        self, company: str | None, body: str = _UNCLEAR, *, rubric: bool = True
    ) -> None:
        """A carousel whose saved slide says ``body``."""
        self.project_id = await self.world.carousel(company)
        async with get_session_maker()() as session:
            await PostgresCarouselRepository(session).create_slide(
                CarouselSlide(
                    project_id=UUID(self.project_id),
                    slide_number=2,
                    slide_type="content",
                    heading="Quem recebe",
                    body=body,
                )
            )
            made = QualityRubricModel(name="QA", criteria=[_CRITERION])
            session.add(made)
            await session.commit()
            rubric_id = str(made.id) if rubric else None
        await self.world.change(self.project_id, rubric_id=rubric_id)

    async def approve(self, body: str = "") -> CarouselWorkflowState:
        """The worker's half of an approval, with an edited slide when given."""
        edits = {"edited_localized_slides": [_slide(body)]} if body else None
        async with get_session_maker()() as session:
            state = await self.world.service.resume_workflow(
                ResumeWorkflowInput(
                    project_id=self.project_id,
                    action=REVIEW_ACTION_APPROVE,
                    reviewer_id=ME,
                    db=session,
                    structured_feedback=edits,
                )
            )
            await session.commit()
        return state

    async def to_final_review(self) -> CarouselWorkflowState:
        """Approve every step before the final review."""
        for _step in range(5):
            await self.approve()
        state = await self.state()
        assert (state["current_phase"], state["phase_status"]) == (
            PHASE_FINAL_REVIEW,
            "awaiting_human",
        )
        return state

    async def state(self) -> CarouselWorkflowState:
        """The workflow as the page reads it."""
        found = await self.world.service._orchestrator.get_state(self.project_id)
        assert found is not None
        return found

    async def publish_approval(self, body: str) -> ResumeStatus:
        """The approval a publish gives, after the saved text became ``body``."""
        async with get_session_maker()() as session:
            await session.execute(
                update(CarouselSlideModel)
                .where(CarouselSlideModel.project_id == self.project_id)
                .values(body=body)
            )
            await session.commit()
            driver = editorial_driver(
                EditorialBuild(
                    session=session,
                    settings=get_settings(),
                    engine_factory=lambda: self.world.service,
                )
            )
            command = ResumeCommand(
                project_id=self.project_id,
                action=REVIEW_ACTION_APPROVE,
                expected_version=(await self.world.row(self.project_id)).lock_version,
                feedback="",
                phase=PHASE_FINAL_REVIEW,
            )
            return (await driver.resume(command)).status

    async def ask(self, body: str = "") -> None:
        """The request's half of an approval: what refuses it at once."""
        feedback = {"edited_localized_slides": [_slide(body)]} if body else None
        request = EditorialWorkflowResumeRequest.model_validate({
            "action": REVIEW_ACTION_APPROVE,
            "expected_version": (await self.world.row(self.project_id)).lock_version,
            "structured_feedback": feedback,
        })
        async with get_session_maker()() as session:
            await validate_resume_workflow_gates(
                request,
                await self.state(),
                ctx=_ResumeGateContext(session, self.project_id, "Topic"),
            )


@pytest_asyncio.fixture(loop_scope="function")
async def review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[ReviewWorld]:
    """The personal studio, a company it serves and one made up for the test."""
    add_new_company(monkeypatch, tmp_path)
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", f"{TEST_COMPANY},{NEW_COMPANY}")
    get_settings.cache_clear()
    async with autopilot_world(tmp_path, monkeypatch) as world:
        judge = StandInJudge()
        world.service._orchestrator._artifact_runner._rubric_judge = judge
        made = ReviewWorld(world, judge)
        write = world.writer.write

        async def _with_slide(state: CarouselWorkflowState) -> dict[str, object]:
            written = await write(state)
            if written and state.get("current_phase") == PHASE_CONTENT:
                written["localized_slides"] = [_slide(_UNCLEAR)]
            return written

        monkeypatch.setattr(world.writer, "write", _with_slide)
        yield made
    monkeypatch.undo()
    get_settings.cache_clear()


def _final(state: CarouselWorkflowState) -> tuple[object, object]:
    return state["phase_status"], state["workflow_status"]


_APPROVED = ("approved", "approved_for_publish")


# Scenario: The final review shows the scores of the saved text
# Scenario: A score below its minimum holds the final approval
# Scenario: A company added later has the hold
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_a_low_score_of_the_saved_text_holds_the_approval(
    review: ReviewWorld, company: str
) -> None:
    await review.open(company)
    scores = (await review.to_final_review())["rubric_scores"]

    [read] = review.judge.read
    assert read.names_slides
    assert read.content == f"Slide 2: Quem recebe\n{_UNCLEAR}"
    [clarity] = scores["criteria"]
    assert (clarity["score"], clarity["threshold"], clarity["slides"]) == (60, 70, [2])
    with pytest.raises(HTTPException) as refused:
        await review.ask()
    assert (refused.value.status_code, refused.value.detail) == (
        422,
        ERR_RUBRIC_SCORE_TOO_LOW,
    )
    assert _final(await review.approve()) != _APPROVED
    assert len(review.judge.read) == 1


# Scenario: A text changed at the final review is scored before the approval counts
async def test_a_changed_text_is_scored_and_then_approved(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY)
    await review.to_final_review()
    await review.ask(_CLEAR)

    held = await review.approve(f"{_UNCLEAR} Sempre.")
    assert held["phase_status"] == "awaiting_human"
    assert held["current_phase"] == PHASE_FINAL_REVIEW
    assert held["workflow_status"] == "draft"
    assert len(review.judge.read) == 2
    row = await review.world.row(review.project_id)
    assert (row.current_phase, row.phase_status) == (
        PHASE_FINAL_REVIEW,
        "awaiting_human",
    )

    assert _final(await review.approve(_CLEAR)) == _APPROVED
    assert review.judge.read[-1].content.endswith(_CLEAR)
    assert (await review.state())["rubric_scores"]["passed"] is True


# Scenario: Nothing is published on an approval the scores held
async def test_a_publish_does_not_take_a_held_approval_for_one(
    review: ReviewWorld,
) -> None:
    await review.open(TEST_COMPANY, _CLEAR)
    await review.to_final_review()

    assert await review.publish_approval(_UNCLEAR) is ResumeStatus.REVIEW_HELD
    assert (await review.state())["workflow_status"] != "approved_for_publish"
    assert await review.publish_approval(_CLEAR) is ResumeStatus.APPLIED
    assert _final(await review.state()) == _APPROVED


# Scenario: The same text is not scored twice
async def test_the_same_text_is_scored_once(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY, _CLEAR)
    await review.to_final_review()
    await review.ask()
    assert _final(await review.approve()) == _APPROVED
    assert len(review.judge.read) == 1


# Scenario: A carousel that could not be scored waits
async def test_a_carousel_without_scores_waits(review: ReviewWorld) -> None:
    await review.open(TEST_COMPANY, _CLEAR)
    review.judge.fails = True
    state = await review.to_final_review()
    assert state["rubric_scores"] == {STATE_KEY_NOT_SCORED: True}
    await review.ask()
    assert (await review.approve())["phase_status"] == "awaiting_human"
    assert len(review.judge.read) == 2

    review.judge.fails = False
    assert _final(await review.approve()) == _APPROVED


# Scenario: A company's carousel without a rubric is approved as before
# Scenario: A personal carousel is approved as before
@pytest.mark.parametrize(("company", "rubric"), [(TEST_COMPANY, False), (None, True)])
async def test_other_carousels_are_approved_as_before(
    review: ReviewWorld, company: str | None, rubric: bool
) -> None:
    await review.open(company, rubric=rubric)
    await review.to_final_review()
    await review.ask()
    assert _final(await review.approve()) == _APPROVED
    assert review.judge.read == []
