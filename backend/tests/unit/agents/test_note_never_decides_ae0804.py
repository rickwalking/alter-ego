"""Saving a note leaves a carousel at the review it waits at.

Gherkin: tests/features/note_never_decides_ae0804.feature

Real engine on an in-memory checkpointer. The outline tests also run the real artifact
runner; only the planning and the drafting models are fakes.
"""

from __future__ import annotations

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_RESEARCH,
    PHASE_STATUS_AWAITING_HUMAN,
    REVIEW_ACTION_APPROVE,
    REVIEW_ACTION_REVISE,
    STRUCTURED_FEEDBACK_TARGET_PHASE_KEY,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models.outline_revision import (
    OutlineRevision,
    OutlineRevisionRequest,
)
from tests.unit.agents.content_feedback_flow_ae0405 import (
    GENERATE_TARGET,
    PROJECT_ID,
    DraftingModel,
    Review,
    build_engine,
    outline,
    review,
    state_of,
)

_PLAN_TARGET = "rag_backend.application.services.carousel.outline_step.generate_outline"
_NOTE = "Fale do retrato de familia"
_STEPS = [PHASE_RESEARCH, PHASE_OUTLINE, PHASE_CONTENT, PHASE_DESIGN, PHASE_IMAGES]
_TO_FINAL_REVIEW = len(_STEPS)
_TO_APPROVED = _TO_FINAL_REVIEW + 1
_APPROVE = Review(action=REVIEW_ACTION_APPROVE)
_CHANGE = Review(action=REVIEW_ACTION_REVISE, feedback=_NOTE)


def _send_back(step: str, note: str = "") -> Review:
    return Review(
        action=REVIEW_ACTION_REVISE,
        feedback=note,
        structured={STRUCTURED_FEEDBACK_TARGET_PHASE_KEY: step},
    )


async def _waits_at(engine: CarouselWorkflowEngine) -> tuple[object, object]:
    state = await state_of(engine)
    return state["current_phase"], state["phase_status"]


async def _texts(engine: CarouselWorkflowEngine) -> list[object]:
    return [draft["draft_text"] for draft in (await state_of(engine))["slide_drafts"]]


def _changed(before: list[object], after: list[object]) -> list[int]:
    pairs = enumerate(zip(before, after, strict=True), 1)
    return [position for position, (old, new) in pairs if old != new]


async def _after_approvals(count: int) -> CarouselWorkflowEngine:
    """A carousel after ``count`` approvals; nothing is written or drawn."""
    engine = CarouselWorkflowEngine(checkpointer=InMemorySaver())
    await engine.start(
        PROJECT_ID,
        {"topic": "Retratos"},
        research_findings=[{"source": "report", "key_points": ["risk"]}],
        outline=outline(),
    )
    for _ in range(count):
        await review(engine, _APPROVE)
    return engine


class _Planner:
    """Stands in for the planner and remembers what it was asked to change."""

    def __init__(self) -> None:
        self.plans = 0
        self.wishes: list[str] = []
        self.changes = 2

    async def __call__(
        self, _agent: object, _request: ModeOutlineRequest
    ) -> list[dict[str, object]]:
        self.plans += 1
        return outline()

    async def revise_outline(self, request: OutlineRevisionRequest) -> OutlineRevision:
        self.wishes.append(request.wish)
        slides = [dict(slide) for slide in request.slides]
        slides[self.changes - 1]["title"] = _NOTE
        return OutlineRevision(slides=slides, changed=(self.changes,))


@pytest.fixture
def planner(monkeypatch: pytest.MonkeyPatch) -> _Planner:
    fake = _Planner()
    monkeypatch.setattr(_PLAN_TARGET, fake)
    return fake


@pytest.fixture
async def sent_back(
    planner: _Planner, monkeypatch: pytest.MonkeyPatch
) -> CarouselWorkflowEngine:
    """A carousel that was finished and sent back to its outline."""
    drafting = DraftingModel()
    monkeypatch.setattr(GENERATE_TARGET, drafting)
    engine = build_engine(drafting, planner)
    await engine.start(
        PROJECT_ID,
        {"topic": "Retratos"},
        research_findings=[{"source": "report", "key_points": ["risk"]}],
    )
    runner = engine._artifact_runner
    for _ in range(3):
        await review(engine, _APPROVE)
    engine.set_artifact_runner(None)
    for _ in range(2):
        await review(engine, _APPROVE)
    assert await _waits_at(engine) == (PHASE_FINAL_REVIEW, PHASE_STATUS_AWAITING_HUMAN)
    engine.set_artifact_runner(runner)
    await review(engine, _send_back(PHASE_OUTLINE))
    return engine


@pytest.mark.unit
@pytest.mark.asyncio
class TestOutlineAfterSendBack:
    async def test_the_outline_is_changed_with_the_note(
        self, sent_back: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: A new outline asked for after a send-back is planned with the note
        await review(sent_back, _CHANGE)

        assert planner.wishes == [_NOTE]
        assert (await state_of(sent_back))["outline"][1]["title"] == _NOTE
        assert await _waits_at(sent_back) == (
            PHASE_OUTLINE,
            PHASE_STATUS_AWAITING_HUMAN,
        )

    async def test_approving_it_as_it_is_plans_nothing(
        self, sent_back: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: An outline approved as it is goes on without a new plan
        before = await _texts(sent_back)
        await review(sent_back, _APPROVE)

        assert (planner.plans, planner.wishes) == (1, [])
        assert (await _waits_at(sent_back))[0] == PHASE_CONTENT
        assert await _texts(sent_back) == before

    async def test_only_the_changed_slide_is_written_again(
        self, sent_back: CarouselWorkflowEngine
    ) -> None:
        # Scenario: Only the texts of a changed plan are written again
        before = await _texts(sent_back)
        await review(sent_back, _CHANGE)
        await review(sent_back, _APPROVE)

        assert _changed(before, await _texts(sent_back)) == [2]
        assert (await state_of(sent_back))["outline_changed_slides"] == []

    async def test_two_rounds_are_both_written(
        self, sent_back: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: Two rounds of changes are both written
        before = await _texts(sent_back)
        await review(sent_back, _CHANGE)
        planner.changes = 4
        await review(sent_back, _CHANGE)
        await review(sent_back, _APPROVE)

        assert _changed(before, await _texts(sent_back)) == [2, 4]

    async def test_a_whole_new_outline_gets_new_texts(
        self, sent_back: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: A whole new outline gets whole new texts
        before = await _texts(sent_back)
        await review(sent_back, Review(action=REVIEW_ACTION_REVISE))
        await review(sent_back, _APPROVE)

        assert planner.plans == 2
        after = await _texts(sent_back)
        assert _changed(before, after) == list(range(1, len(before)))


@pytest.mark.unit
@pytest.mark.asyncio
class TestNoteNeverDecides:
    @pytest.mark.parametrize("step", _STEPS)
    async def test_a_note_leaves_the_carousel_at_its_step(self, step: str) -> None:
        # Scenario: A note leaves a carousel that was sent back at its step
        engine = await _after_approvals(_TO_FINAL_REVIEW)
        await review(engine, _send_back(step))

        await engine.update_state(PROJECT_ID, {"revision_count": {step: 1}})
        assert (await state_of(engine))["current_phase"] == step

        await review(engine, _CHANGE)
        assert await _waits_at(engine) == (step, PHASE_STATUS_AWAITING_HUMAN)

    @pytest.mark.parametrize("step", _STEPS)
    async def test_an_approved_carousel_goes_to_the_step(self, step: str) -> None:
        # Scenario: An approved carousel sent back with a note goes to the step
        engine = await _after_approvals(_TO_APPROVED)

        await review(engine, _send_back(step, _NOTE))

        assert await _waits_at(engine) == (step, PHASE_STATUS_AWAITING_HUMAN)

    async def test_a_note_keeps_an_approved_carousel_approved(self) -> None:
        # Scenario: A note on an approved carousel keeps it approved
        engine = await _after_approvals(_TO_APPROVED)

        await engine.update_state(PROJECT_ID, {"revision_count": {PHASE_IMAGES: 1}})

        state = await state_of(engine)
        assert state["workflow_status"] == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
        assert state["quality_passed"] is True
        await review(engine, _send_back(PHASE_IMAGES))
        assert (await _waits_at(engine))[0] == PHASE_IMAGES

    async def test_a_second_send_back_goes_where_asked(self) -> None:
        # Scenario: A second send-back goes where the person asks
        engine = await _after_approvals(_TO_FINAL_REVIEW)
        await review(engine, _send_back(PHASE_IMAGES))
        await review(engine, _APPROVE)
        assert (await _waits_at(engine))[0] == PHASE_FINAL_REVIEW

        await review(engine, _send_back(PHASE_CONTENT, _NOTE))

        assert await _waits_at(engine) == (PHASE_CONTENT, PHASE_STATUS_AWAITING_HUMAN)
