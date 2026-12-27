"""How the last run of a carousel went, told over its stored workflow state.

A run that is going on, or that broke, writes only the carousel's row. The stored
state still has what the step before it left there.
"""

from __future__ import annotations

from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_FAILED,
    PHASE_STATUS_IN_PROGRESS,
)


def tell_last_run(state: CarouselWorkflowState, row_status: str) -> None:
    """Put the status of the row in ``state`` when the row knows better.

    A review that waits for a person stays open after a failure: the person can still
    answer it.
    """
    waits_for_person = str(state.get("phase_status", "")) == PHASE_STATUS_AWAITING_HUMAN
    if waits_for_person and row_status == PHASE_STATUS_IN_PROGRESS:
        state.update(phase_status=PHASE_STATUS_IN_PROGRESS, decision_taken=True)
    if not waits_for_person and row_status == PHASE_STATUS_FAILED:
        state.update(phase_status=PHASE_STATUS_FAILED)


__all__ = ["tell_last_run"]
