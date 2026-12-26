"""Score a company's saved carousel inside the workflow, traced like its phases."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rag_backend.application.services.carousel.final_review_scores import (
    FinalScores,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_FINAL_REVIEW
from rag_backend.domain.constants.langfuse_tracing import (
    TRACE_FIELD_PHASE,
    TRACE_FIELD_PROJECT_ID,
)
from rag_backend.infrastructure.monitoring_langfuse import phase_trace

if TYPE_CHECKING:
    from rag_backend.application.services.carousel.phase_artifact_runner import (
        PhaseArtifactRunner,
    )


async def final_scores(
    state: CarouselWorkflowState, runner: PhaseArtifactRunner | None
) -> FinalScores:
    """The scores of the saved text; nothing to store or hold without a runner."""
    if runner is None:
        return FinalScores()
    fields = {
        TRACE_FIELD_PHASE: PHASE_FINAL_REVIEW,
        TRACE_FIELD_PROJECT_ID: str(state.get("project_id", "")),
    }
    with phase_trace(fields, trace_input=fields):
        return await runner.score_final_text(state)


__all__ = ["final_scores"]
