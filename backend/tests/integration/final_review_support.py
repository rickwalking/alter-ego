"""One company carousel driven to its final review and approved there, with a stand-in judge."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

import pytest
import pytest_asyncio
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

CLEAR = "Metade do capital vai ao cônjuge."
UNCLEAR = "O capital observa a ordem de vocação."
CRITERION = {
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
        low = UNCLEAR in request.content
        answer = JudgedCriterion("clarity", 60 if low else 90, "", (2,) if low else ())
        return build_rubric_evaluation(request.rubric, [answer])


def slide_saying(body: str) -> dict[str, object]:
    copy = {"slide_type": "content", "heading": "Quem recebe", "body": body}
    return {
        "slide_index": 2,
        "slide_type": "content",
        "presentation_pt": copy,
        "presentation_en": {**copy, "heading": "Who receives", "body": "Half."},
    }


def _feedback(body: str, reason: str) -> dict[str, object] | None:
    sent: dict[str, object] = {}
    if body:
        sent["edited_localized_slides"] = [slide_saying(body)]
    if reason:
        sent["approval_reason"] = reason
    return sent or None


@dataclass
class ReviewWorld:
    """One carousel driven through the real workflow, approval by approval."""

    world: AutopilotWorld
    judge: StandInJudge
    project_id: str = ""

    async def open(
        self, company: str | None, body: str = UNCLEAR, *, rubric: bool = True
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
            made = QualityRubricModel(name="QA", criteria=[CRITERION])
            session.add(made)
            await session.commit()
            rubric_id = str(made.id) if rubric else None
        await self.world.change(self.project_id, rubric_id=rubric_id)

    async def approve(self, body: str = "", reason: str = "") -> CarouselWorkflowState:
        """The worker's half of an approval, with an edited slide or a reason."""
        edits = _feedback(body, reason)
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

    async def ask(self, body: str = "", reason: str = "") -> None:
        """The request's half of an approval: what refuses it at once."""
        feedback = _feedback(body, reason)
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
                written["localized_slides"] = [slide_saying(UNCLEAR)]
            return written

        monkeypatch.setattr(world.writer, "write", _with_slide)
        yield made
    monkeypatch.undo()
    get_settings.cache_clear()


def final_status(state: CarouselWorkflowState) -> tuple[object, object]:
    """The step's status and the carousel's, after a decision."""
    return state["phase_status"], state["workflow_status"]


APPROVED = ("approved", "approved_for_publish")
