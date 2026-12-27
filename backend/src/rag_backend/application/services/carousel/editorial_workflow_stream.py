"""What an open carousel page receives: where the workflow stands, then each event."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import Protocol

from rag_backend.application.services.carousel.carousel_run_work import (
    get_run_work,
    run_work_event,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EventParams,
    build_phase_change_event,
    build_progress_event,
    build_review_gate_payload,
    build_review_required_event,
)
from rag_backend.application.services.carousel.workflow_sse_hub import (
    get_workflow_sse_hub,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_STATUS_AWAITING_HUMAN


class WorkflowStateReader(Protocol):
    """Knows where a carousel's workflow stands."""

    async def get_state(self, project_id: str) -> CarouselWorkflowState | None:
        """The stored state, or None when the workflow has none yet."""
        ...


def _snapshot(
    project_id: str,
    state: CarouselWorkflowState,
    phase_progress: dict[str, object] | None,
) -> Iterator[dict[str, object]]:
    """Where the workflow stands now, as events."""
    current_phase = str(state.get("current_phase", ""))
    yield build_phase_change_event(
        project_id,
        current_phase,
        str(state.get("phase_status", "")),
    )

    resolved_progress = phase_progress
    if resolved_progress is None:
        raw_progress = state.get("phase_progress")
        if isinstance(raw_progress, dict):
            resolved_progress = raw_progress

    if resolved_progress:
        yield build_progress_event(project_id, current_phase, resolved_progress)

    phase_status = str(state.get("phase_status", ""))
    if phase_status == PHASE_STATUS_AWAITING_HUMAN:
        yield build_review_required_event(
            EventParams(project_id=project_id, phase=current_phase),
            phase_status=phase_status,
            gate_payload=build_review_gate_payload(state),
        )


async def stream_workflow_phase_updates(
    workflow: WorkflowStateReader,
    project_id: str,
    *,
    phase_progress: dict[str, object] | None = None,
) -> AsyncIterator[dict[str, object]]:
    """Yield initial workflow snapshot events, then hub updates.

    A carousel whose first step is being made has no state yet: it gets what is being
    done now instead.
    """
    state = await workflow.get_state(project_id)
    if state is not None and str(state.get("current_phase", "")):
        for event in _snapshot(project_id, state, phase_progress):
            yield event
    elif (work := get_run_work(project_id)) is not None:
        yield run_work_event(project_id, work)

    hub = get_workflow_sse_hub()
    async for event in hub.listen(project_id):
        yield event


__all__ = ["WorkflowStateReader", "stream_workflow_phase_updates"]
