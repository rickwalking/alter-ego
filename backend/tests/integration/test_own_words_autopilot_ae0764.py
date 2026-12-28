"""The autopilot and the owner's retry on a text a person wrote.

The real ``EditorialWorkflowService``, graph, checkpointer and driver; only the model
work is faked.

Feature: tests/features/own_words_autopilot_ae0764.feature
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

import pytest

from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.presentation_review import (
    resolve_presentation_review_from_state,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.modules.autopilot.constants import GATE_CONTENT, REASON_PERSONA_SCORE
from rag_backend.modules.autopilot.domain.gate import (
    GateAction,
    ResumeCommand,
    ResumeStatus,
)
from rag_backend.modules.autopilot.domain.policy import decide
from rag_backend.modules.editorial.public import EditorialWorkflowEngine
from rag_backend.modules.generation_queue.domain.owner_retry import (
    OwnerRetryCommand,
    RetrySurface,
)
from rag_backend.modules.generation_queue.infrastructure.owner_retry_facts import (
    OwnerRetryFacts,
)
from tests.integration import test_autopilot_resume_runs_phase as ae0363
from tests.integration.test_autopilot_persona_unscored import _DRAFTS
from tests.integration.test_autopilot_resume_runs_phase import _approve, world
from tests.unit.agents.content_feedback_flow_ae0405 import edited_slide, manual_fixes

__all__ = ["world"]

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]

_HIGH, _LOW, _LOWEST = 90.0, 66.0, 50.0


def _judged(monkeypatch: pytest.MonkeyPatch, low: Mapping[str, float]) -> None:
    """The content step writes its slides and scores them; ``low`` are the low ones."""

    async def _ensure(_llm: object, state: CarouselWorkflowState) -> dict[str, object]:
        if state.get("current_phase") != GATE_CONTENT:
            return {}
        held = cast(dict[str, dict[str, object]], state.get("persona_scores") or {})
        keys = [f"slide_{number}" for number in range(1, len(_DRAFTS) + 1)]
        return {
            "slide_drafts": list(_DRAFTS),
            "persona_scores": {
                key: {**held.get(key, {}), "overall": low.get(key, _HIGH)}
                for key in keys
            },
        }

    monkeypatch.setattr(ae0363._Llm, "ensure", _ensure)


async def _state(world: ae0363._World) -> CarouselWorkflowState:
    state = await world.service.get_workflow_state(world.project_id)
    assert state is not None
    return state


async def _rewrite(world: ae0363._World, index: int) -> None:
    """A person writes slide ``index`` and saves it."""
    state = await _state(world)
    shown = cast(
        CarouselWorkflowState,
        {**state, **resolve_presentation_review_from_state(state)},
    )
    sent = manual_fixes(edited_slide(shown, index))
    await world.service.resume_workflow(
        ResumeWorkflowInput(
            project_id=world.project_id,
            action=sent.action,
            reviewer_id="owner",
            structured_feedback=sent.structured,
            db=world.session,
        )
    )
    await world.session.commit()


async def test_a_low_score_of_a_persons_text_does_not_stop_it(
    world: ae0363._World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario: A low score of a person's text does not stop the autopilot"""
    _judged(monkeypatch, {"slide_3": _LOW})
    assert await _approve(world) is ResumeStatus.APPLIED
    held = decide(await world.driver.read_gate(world.project_id))
    assert (held.action, held.reason) == (GateAction.REVISE, REASON_PERSONA_SCORE)

    await _rewrite(world, 3)

    gate = await world.driver.read_gate(world.project_id)
    assert (gate.phase, gate.persona_score) == (GATE_CONTENT, _HIGH)
    assert decide(gate).action is GateAction.APPROVE
    result = await world.driver.resume(
        ResumeCommand(
            project_id=world.project_id,
            action="approve",
            expected_version=gate.lock_version,
            feedback="",
            phase=gate.phase,
        )
    )
    assert result.status is ResumeStatus.APPLIED
    assert (await _state(world)).get("content_approved")


async def test_another_low_score_still_counts(
    world: ae0363._World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario: A low score of the model's text still stops it
    Scenario: A retry does not blame a person's text
    """
    _judged(monkeypatch, {"slide_3": _LOWEST, "slide_4": _LOW})
    assert await _approve(world) is ResumeStatus.APPLIED
    await _rewrite(world, 3)

    gate = await world.driver.read_gate(world.project_id)
    decision = decide(gate)
    assert gate.persona_score == _LOW
    assert (decision.action, decision.reason) == (
        GateAction.REVISE,
        REASON_PERSONA_SCORE,
    )

    engine = cast(EditorialWorkflowEngine, world.service)
    facts = await OwnerRetryFacts(world.session, engine).read(
        OwnerRetryCommand(
            project_id=world.project_id,
            actor_id="owner",
            surface=RetrySurface.WEB,
            expected_version=gate.lock_version,
        )
    )
    assert facts is not None
    assert facts.checkpoint.persona_score == _LOW
