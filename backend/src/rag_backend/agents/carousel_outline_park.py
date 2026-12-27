"""Durable outline-review artifacts.

The outline node plans the deck (and writes its openings) BEFORE its review
interrupt, and LangGraph replays the whole node on resume. An interrupted node's
return value is never committed, so without this the replay planned again and the
content was drafted from an outline nobody reviewed.

The node puts the new outline on the interrupt payload; once the graph parks, the
engine writes it to the checkpoint and re-parks, so the replay finds it there.
"""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.agents.harness.interrupts import iter_interrupt_values
from rag_backend.application.services.carousel.content_feedback_lifecycle import (
    active_feedback_notes,
)
from rag_backend.domain.constants.carousel_workflow import (
    INTERRUPT_TYPE_OUTLINE_REVIEW,
    PHASE_OUTLINE,
)
from rag_backend.domain.constants.content_feedback import PAYLOAD_KEY_PARKED_ARTIFACTS
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_OUTLINE,
    STATE_FIELD_OUTLINE_IN_REVISION,
)
from rag_backend.domain.round_answer import notes_answered

FIELD_OUTLINE_APPROVED = "outline_approved"
_FIELD_CURRENT_PHASE = "current_phase"
_PAYLOAD_TYPE_KEY = "type"


def parked_outline_updates(snapshot: object) -> dict[str, object] | None:
    """Checkpoint updates for an outline review parked with an unsaved outline.

    ``None`` when the graph is not parked at the outline review or the payload
    carries nothing new (a replay that reused the saved outline). The approval is
    reset so the write re-enters the outline gate instead of passing it.
    """
    for payload in iter_interrupt_values(snapshot):
        if payload.get(_PAYLOAD_TYPE_KEY) != INTERRUPT_TYPE_OUTLINE_REVIEW:
            continue
        artifacts = payload.get(PAYLOAD_KEY_PARKED_ARTIFACTS)
        if isinstance(artifacts, dict) and artifacts:
            return {
                **artifacts,
                FIELD_OUTLINE_APPROVED: False,
                _FIELD_CURRENT_PHASE: PHASE_OUTLINE,
            }
    return None


def has_no_outline_to_review(snapshot: object) -> bool:
    """True when the outline step is next, with no open review and no saved outline.

    A plan that failed leaves the graph here. An answer sent now is about an outline
    nobody saw, so the step has to run (and open its review) without it.
    """
    if (getattr(snapshot, "next", ()) or ()) != (PHASE_OUTLINE,):
        return False
    if any(True for _ in iter_interrupt_values(snapshot)):
        return False
    values = getattr(snapshot, "values", None)
    return isinstance(values, dict) and not values.get(STATE_FIELD_OUTLINE)


def dropped_outline_updates(
    state: Mapping[str, object], review_update: Mapping[str, object]
) -> dict[str, object]:
    """Take an outline that was not approved out of the review.

    The next entry plans a new one, unless the person said what to change: then the
    outline they saw is kept aside to be changed. The state that replays the decision
    already holds the new note.
    """
    if review_update.get(FIELD_OUTLINE_APPROVED):
        return {}
    notes = len(active_feedback_notes(state, PHASE_OUTLINE))
    asked = notes > notes_answered(state, PHASE_OUTLINE)
    return {
        STATE_FIELD_OUTLINE: [],
        STATE_FIELD_OUTLINE_IN_REVISION: (
            state.get(STATE_FIELD_OUTLINE) or [] if asked else []
        ),
    }


__all__ = [
    "dropped_outline_updates",
    "has_no_outline_to_review",
    "parked_outline_updates",
]
