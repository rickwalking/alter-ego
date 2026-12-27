"""Reviewer-note history for the workflow state response.

moves a content note out of ``phase_feedback`` once the regeneration
used it, so ``phase_feedback.content`` reads ``[]`` after every content
revision even though the note was applied. The consumed notes live in
``phase_feedback_history``; this extractor exposes them on the API.
"""

from __future__ import annotations

from collections.abc import Callable

from rag_backend.api.schemas.carousel_workflow import (
    PhaseFeedbackHistoryEntryResponse,
    RoundAnswerResponse,
)
from rag_backend.application.services.carousel.content_feedback_lifecycle import (
    feedback_history,
)
from rag_backend.domain.constants.content_feedback import (
    STATE_FIELD_FEEDBACK_HISTORY,
)
from rag_backend.domain.round_answer import (
    STATE_FIELD_ROUND_ANSWERS,
    answer_at,
    outcome_at,
)


def phase_feedback_history_field(
    state: dict[str, object],
) -> dict[str, list[PhaseFeedbackHistoryEntryResponse]]:
    """Consumed notes per phase, oldest first (phases without notes omitted)."""
    raw = state.get(STATE_FIELD_FEEDBACK_HISTORY)
    if not isinstance(raw, dict):
        return {}
    history: dict[str, list[PhaseFeedbackHistoryEntryResponse]] = {}
    for phase in raw:
        entries = [
            PhaseFeedbackHistoryEntryResponse(**entry)
            for entry in feedback_history(state, str(phase))
        ]
        if entries:
            history[str(phase)] = entries
    return history


def round_answers_field(state: dict[str, object]) -> dict[str, RoundAnswerResponse]:
    """The newest answer of each step that has one."""
    raw = state.get(STATE_FIELD_ROUND_ANSWERS)
    phases = [str(phase) for phase in raw] if isinstance(raw, dict) else []
    return {
        phase: RoundAnswerResponse.model_validate(answer_at(state, phase))
        for phase in phases
        if outcome_at(state, phase) is not None
    }


FEEDBACK_FIELDS: tuple[tuple[str, Callable[[dict[str, object]], object]], ...] = (
    (STATE_FIELD_FEEDBACK_HISTORY, phase_feedback_history_field),
    (STATE_FIELD_ROUND_ANSWERS, round_answers_field),
)
"""What the response says about feedback, each with how it is read."""

__all__ = ["FEEDBACK_FIELDS", "phase_feedback_history_field", "round_answers_field"]
