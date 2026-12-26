"""Pure rules for editorial resume control flow."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from rag_backend.domain.constants.carousel_rubric import (
    STATE_KEY_NOT_SCORED,
    STATE_KEY_RUBRIC_SCORES,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_AWAITING_HUMAN,
    REVIEW_ACTION_APPROVE,
    SEND_BACK_TARGET_PHASE_KEY,
)

if TYPE_CHECKING:
    from rag_backend.application.services.carousel.editorial_workflow_resume_runner import (
        BackgroundResumeParams,
    )

_CRITERIA, _PASSED = "criteria", "passed"


def held_by_scores(state: Mapping[str, object]) -> bool:
    """Whether a final approval came back because of its scores, as it should."""
    if state.get(SEND_BACK_TARGET_PHASE_KEY) != PHASE_FINAL_REVIEW:
        return False
    scores = state.get(STATE_KEY_RUBRIC_SCORES)
    if not isinstance(scores, dict):
        return False
    criteria = scores.get(_CRITERIA)
    return bool(scores.get(STATE_KEY_NOT_SCORED)) or any(
        isinstance(each, dict) and not each.get(_PASSED)
        for each in (criteria if isinstance(criteria, list) else ())
    )


def detect_resume_stuck(
    params: BackgroundResumeParams,
    prior_phase: str,
    state: dict[str, object],
) -> bool:
    """Return True when an approve resume completed but phase did not advance."""
    if params.action != REVIEW_ACTION_APPROVE:
        return False
    current_phase = str(state.get("current_phase", ""))
    current_status = str(state.get("phase_status", ""))
    return bool(
        prior_phase
        and current_phase == prior_phase
        and current_status == PHASE_STATUS_AWAITING_HUMAN
        and not held_by_scores(state)
    )


__all__ = ["detect_resume_stuck", "held_by_scores"]
