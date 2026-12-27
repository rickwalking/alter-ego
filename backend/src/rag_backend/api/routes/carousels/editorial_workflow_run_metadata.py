"""What the workflow state says about the run that is working on a carousel now."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from rag_backend.api.schemas.carousel_workflow import (
    EditorialWorkflowStateResponse,
    RunWorkResponse,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_BRIEF,
    PHASE_RESEARCH,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_IN_PROGRESS,
    RUN_ACTION_COMPANY_FIX,
)
from rag_backend.domain.run_work import phase_being_made


@dataclass(frozen=True)
class RunMetadataInput:
    """Row-sourced run metadata overlaid on the state response.

    ``at_gate`` tells that the run of ``action`` has not left the gate of its decision.
    """

    run_started_at: datetime | None
    run_stage: str | None
    run_work: dict[str, object] | None = None
    action: str | None = None
    waiting_ahead: int | None = None
    running: bool = False
    at_gate: bool = False


def _made(phase: str, run: RunMetadataInput) -> str | None:
    """The step the run makes: past its gate, the workflow names it itself.

    A carousel that starts still stands at its brief while the research is made. The gate
    of an approved carousel does not count as one, so a company's fix there is known by
    its action alone.
    """
    if phase == PHASE_BRIEF:
        return PHASE_RESEARCH
    if run.at_gate or run.action == RUN_ACTION_COMPANY_FIX:
        return phase_being_made(phase, run.action)
    return phase


def apply_run_metadata(
    response: EditorialWorkflowStateResponse,
    run: RunMetadataInput,
) -> EditorialWorkflowStateResponse:
    """Attach run metadata ONLY while the workflow reports in_progress.

    The reload path reconstructs the in-progress banner from this response
    alone (no dependency on having witnessed the run.started SSE event). A run after an
    approval leaves "approved" in the workflow until its step ends; the row knows better.
    """
    if run.running and response.phase_status == PHASE_STATUS_APPROVED:
        response = response.model_copy(
            update={"phase_status": PHASE_STATUS_IN_PROGRESS}
        )
    if response.phase_status != PHASE_STATUS_IN_PROGRESS:
        return response
    return response.model_copy(
        update={
            "run_started_at": run.run_started_at,
            "run_stage": run.run_stage,
            "run_work": run.run_work and RunWorkResponse.model_validate(run.run_work),
            "run_phase": _made(response.current_phase, run),
            "waiting_ahead": run.waiting_ahead,
        }
    )


__all__ = ["RunMetadataInput", "apply_run_metadata"]
