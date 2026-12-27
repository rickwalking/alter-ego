"""The step each carousel of the board is being taken through right now."""

from __future__ import annotations

from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_workflow import PHASE_BRIEF, PHASE_RESEARCH
from rag_backend.domain.run_work import phase_being_made
from rag_backend.modules.generation_queue.constants import (
    KIND_WORKFLOW_RESUME,
    STATUS_RUNNING,
)
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)


def _made(phase: str, payload: dict[str, object]) -> str | None:
    if phase == PHASE_BRIEF:
        return PHASE_RESEARCH
    action = payload.get("action")
    return phase_being_made(phase, action if isinstance(action, str) else None)


async def steps_now(session: AsyncSession, phases: Mapping[str, str]) -> dict[str, str]:
    """The step made by each running job of the carousels in ``phases``.

    ``phases`` holds the step each carousel stands at: its row keeps the gate of the
    decision until the run ends. A step that waits for its turn, or that the decision
    does not tell, is left out.
    """
    if not phases:
        return {}
    run = GenerationRunModel
    rows = await session.execute(
        select(run.carousel_project_id, run.payload).where(
            run.carousel_project_id.in_(list(phases)),
            run.kind == KIND_WORKFLOW_RESUME,
            run.status == STATUS_RUNNING,
        )
    )
    made = {
        str(project_id): _made(phases[str(project_id)], payload or {})
        for project_id, payload in rows.all()
    }
    return {project_id: step for project_id, step in made.items() if step}


__all__ = ["steps_now"]
