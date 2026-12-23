"""What an approval with edits approves, for a deck with claim rules."""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

from rag_backend.application.services.carousel.presentation_review_edits import (
    apply_localized_slide_edits,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_CLAIM_RULES,
)


def deck_to_approve(
    prior: CarouselWorkflowState, feedback: Mapping[str, object] | None
) -> CarouselWorkflowState:
    """``prior`` with the edits sent along with the approval.

    A deck without claim rules is returned as it is.
    """
    edited = (feedback or {}).get(STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY)
    if not prior.get(STATE_FIELD_CLAIM_RULES) or not isinstance(edited, list):
        return prior
    slides = [each for each in edited if isinstance(each, dict)]
    if not slides:
        return prior
    return cast(
        CarouselWorkflowState, {**prior, **apply_localized_slide_edits(prior, slides)}
    )


__all__ = ["deck_to_approve"]
