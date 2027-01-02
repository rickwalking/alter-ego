"""What the workflow state says about the newest feedback.

Gherkin: tests/features/feedback_rounds_ae0745.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.api.routes.carousels.editorial_workflow_routes_response import (
    build_editorial_workflow_state_response,
)
from rag_backend.application.services.carousel.editorial_workflow_sse_build import (
    build_review_gate_payload,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_OUTLINE, PHASE_RESEARCH
from rag_backend.domain.round_answer import RoundAnswer, RoundOutcome, with_answer
from rag_backend.modules.autopilot.domain.gate import SnapshotParts
from rag_backend.modules.autopilot.domain.snapshot import (
    assemble_snapshot,
)

_FIELD = "round_answers"


def _shown(state: dict[str, object]) -> dict[str, object]:
    return build_editorial_workflow_state_response(state).model_dump(mode="json")


@pytest.mark.unit
def test_the_answer_of_each_step_is_shown() -> None:
    answer = RoundAnswer(
        outcome=RoundOutcome.PARTLY,
        said="Mudei o 2.",
        slides=(2,),
        stayed=(4,),
        unknown=(99,),
        notes=1,
    )
    state = {"project_id": "p", **with_answer({}, PHASE_OUTLINE, answer)}

    assert _shown(state)[_FIELD] == {
        PHASE_OUTLINE: {
            "outcome": "partly",
            "said": "Mudei o 2.",
            "slides": [2],
            "stayed": [4],
            "unknown": [99],
            "added": 0,
            "removed": 0,
        }
    }


@pytest.mark.unit
@pytest.mark.parametrize(
    "stored", [None, {}, "x", {PHASE_OUTLINE: {"outcome": "unheard of"}}]
)
def test_a_carousel_without_an_answer_shows_none(stored: object) -> None:
    assert _FIELD not in _shown({"project_id": "p", _FIELD: stored})


# Scenario: Nothing about the topic is said out loud
@pytest.mark.unit
@pytest.mark.parametrize("outcome", list(RoundOutcome))
def test_the_autopilot_reads_that_nothing_was_about_the_topic(
    outcome: RoundOutcome,
) -> None:
    state = with_answer({}, PHASE_RESEARCH, RoundAnswer(outcome=outcome))
    snapshot = assemble_snapshot(
        SnapshotParts(
            state=state, images=(), slides_total=6, lock_version=1, stale=False
        )
    )
    assert snapshot.off_topic is (outcome is RoundOutcome.OFF_TOPIC)


@pytest.mark.unit
def test_the_live_review_event_always_tells_the_answers() -> None:
    answered = with_answer(
        {}, PHASE_OUTLINE, RoundAnswer(outcome=RoundOutcome.CHANGED, slides=(2,))
    )
    for state, told in (({}, {}), (answered, answered[_FIELD])):
        event = build_review_gate_payload(cast(CarouselWorkflowState, state))
        assert event[_FIELD] == told
