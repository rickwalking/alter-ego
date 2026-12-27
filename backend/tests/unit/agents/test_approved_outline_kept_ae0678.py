"""The outline a reviewer approves is the one the carousel uses.

Gherkin: tests/features/approved_outline_kept_ae0678.feature

Real engine + real artifact runner on an in-memory checkpointer; only the planning
and the drafting models are fakes.
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import cast

import pytest

from rag_backend.agents.carousel_outline_park import parked_outline_updates
from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
    picked_hook_updates,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.constants.carousel_workflow import (
    INTERRUPT_TYPE_OUTLINE_REVIEW,
    PHASE_CONTENT,
    PHASE_OUTLINE,
    REVIEW_ACTION_APPROVE,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.constants.content_feedback import PAYLOAD_KEY_PARKED_ARTIFACTS
from rag_backend.domain.constants.content_mode import CONTENT_MODE_EDUCATIONAL
from rag_backend.domain.constants.presentation_policy import (
    PRESENTATION_POLICY_VERSION_EDUCATIONAL_V1,
    PRESENTATION_POLICY_VERSION_HERO_LOWER_THIRD_V3,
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
    review,
    state_of,
)

_SERVICES = "rag_backend.application.services.carousel."
PICKED = "O gancho que o dono escolheu"


def _planned(call: int) -> list[dict[str, object]]:
    return [
        {"slide_index": index, "title": f"Plano {call}, slide {index}"}
        for index in range(1, 8)
    ]


class _Planner:
    """Stands in for the planner: every call writes another outline."""

    def __init__(self) -> None:
        self.calls = 0
        self.fail_next = False

    async def __call__(
        self, _agent: object, _request: ModeOutlineRequest
    ) -> list[dict[str, object]]:
        if self.fail_next:
            self.fail_next = False
            raise ValueError(ERR_INVALID_JSON)
        self.calls += 1
        return _planned(self.calls)

    async def revise_outline(self, request: OutlineRevisionRequest) -> OutlineRevision:
        slides = await self(None, cast(ModeOutlineRequest, request))
        return OutlineRevision(slides=slides, changed=tuple(range(1, 8)))


@pytest.fixture
def planner(monkeypatch: pytest.MonkeyPatch) -> _Planner:
    fake = _Planner()
    monkeypatch.setattr(f"{_SERVICES}outline_step.generate_outline", fake)
    return fake


@pytest.fixture
async def engine(
    planner: _Planner, monkeypatch: pytest.MonkeyPatch
) -> CarouselWorkflowEngine:
    """A workflow waiting at the outline review."""
    drafting = DraftingModel()
    monkeypatch.setattr(GENERATE_TARGET, drafting)
    waiting = build_engine(drafting, planner)
    await waiting.start(
        PROJECT_ID,
        {"topic": "Agentes"},
        research_findings=[{"source": "report", "key_points": ["risk"]}],
    )
    await waiting.resume(PROJECT_ID, {"action": REVIEW_ACTION_APPROVE})
    return waiting


async def _titles(engine: CarouselWorkflowEngine) -> list[object]:
    return [slide["title"] for slide in (await state_of(engine))["outline"]]


def _titles_of(call: int) -> list[object]:
    return [slide["title"] for slide in _planned(call)]


def _brief(hook_text: str) -> ContentModeBrief:
    return ContentModeBrief(
        content_mode=CONTENT_MODE_EDUCATIONAL,
        policy=load_presentation_policy(PRESENTATION_POLICY_VERSION_EDUCATIONAL_V1),
        hook_text=hook_text,
    )


@pytest.mark.unit
@pytest.mark.asyncio
class TestOutlineReview:
    async def test_approving_keeps_the_outline_the_reviewer_saw(
        self, engine: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: Approving keeps the outline the reviewer saw
        assert await _titles(engine) == _titles_of(1)
        assert (await state_of(engine))["current_phase"] == PHASE_OUTLINE

        await review(engine, Review(action=REVIEW_ACTION_APPROVE))

        assert planner.calls == 1
        assert await _titles(engine) == _titles_of(1)
        assert (await state_of(engine))["current_phase"] == PHASE_CONTENT

    async def test_requesting_changes_changes_the_outline(
        self, engine: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: Requesting changes changes the outline
        await review(engine, Review(action=REVIEW_ACTION_REVISE, feedback="Outro"))
        assert await _titles(engine) == _titles_of(2)
        assert (await state_of(engine))["current_phase"] == PHASE_OUTLINE

        await review(engine, Review(action=REVIEW_ACTION_APPROVE))

        assert planner.calls == 2
        assert await _titles(engine) == _titles_of(2)

    async def test_requesting_changes_twice_plans_a_third_outline(
        self, engine: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: Requesting changes twice plans a third outline
        for _ in range(2):
            await review(engine, Review(action=REVIEW_ACTION_REVISE, feedback="Outro"))

        assert planner.calls == 3
        assert await _titles(engine) == _titles_of(3)

    async def test_the_picked_opening_reaches_slide_one(
        self, engine: CarouselWorkflowEngine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Scenario: The opening picked during the review reaches slide 1
        async def picked(_db: object, _project_id: str) -> ContentModeBrief:
            return _brief(PICKED)

        monkeypatch.setattr(
            f"{_SERVICES}phase_artifact_runner.load_content_mode_brief", picked
        )

        await review(engine, Review(action=REVIEW_ACTION_APPROVE))

        assert await _titles(engine) == [PICKED, *_titles_of(1)[1:]]

    async def test_a_failed_plan_leaves_no_outline_to_approve(
        self, engine: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: A failed plan leaves no outline to approve
        planner.fail_next = True
        with pytest.raises(ValueError, match=ERR_INVALID_JSON):
            await review(engine, Review(action=REVIEW_ACTION_REVISE, feedback="Outro"))
        assert not (await state_of(engine)).get("outline")

        await engine.continue_pending(PROJECT_ID)

        assert await _titles(engine) == _titles_of(2)
        assert (await state_of(engine))["current_phase"] == PHASE_OUTLINE

    async def test_an_approval_after_a_failed_plan_does_not_pass_the_review(
        self, engine: CarouselWorkflowEngine, planner: _Planner
    ) -> None:
        # Scenario: An approval sent after a failed plan does not pass the review
        planner.fail_next = True
        with pytest.raises(ValueError, match=ERR_INVALID_JSON):
            await review(engine, Review(action=REVIEW_ACTION_REVISE, feedback="Outro"))

        await review(engine, Review(action=REVIEW_ACTION_APPROVE))

        assert (await state_of(engine))["current_phase"] == PHASE_OUTLINE
        assert await _titles(engine) == _titles_of(2)

        await review(engine, Review(action=REVIEW_ACTION_APPROVE))

        assert (await state_of(engine))["current_phase"] == PHASE_CONTENT
        assert await _titles(engine) == _titles_of(2)

    async def test_an_outline_planned_again_waits_for_approval(self) -> None:
        # Scenario: An outline planned again after an earlier approval waits for approval
        payload = {
            "type": INTERRUPT_TYPE_OUTLINE_REVIEW,
            PAYLOAD_KEY_PARKED_ARTIFACTS: {"outline": _planned(2)},
        }
        waiting = SimpleNamespace(
            values={"outline_approved": True},
            interrupts=(SimpleNamespace(value=payload),),
            tasks=(),
        )
        saved = parked_outline_updates(waiting)
        assert saved is not None
        assert saved["outline"] == _planned(2)
        assert saved["outline_approved"] is False


@pytest.mark.unit
class TestPickedHook:
    def test_nothing_changes_without_a_new_pick(self) -> None:
        outline = _planned(1)
        fixed = replace(
            _brief(PICKED),
            policy=load_presentation_policy(
                PRESENTATION_POLICY_VERSION_HERO_LOWER_THIRD_V3
            ),
        )
        assert picked_hook_updates(None, outline) == {}
        assert picked_hook_updates(_brief(""), outline) == {}
        assert picked_hook_updates(_brief(PICKED), []) == {}
        assert picked_hook_updates(_brief(str(outline[0]["title"])), outline) == {}
        assert picked_hook_updates(fixed, outline) == {}

    def test_a_workflow_that_is_not_waiting_has_nothing_to_save(self) -> None:
        assert parked_outline_updates(object()) is None
