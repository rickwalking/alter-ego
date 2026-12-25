"""Queue the model fix of a company's carousel for the generation worker.

Like a resume, the lock bump, the queued run and the ``in_progress`` flip share one
transaction, and the web process never runs the models.
"""

from __future__ import annotations

from rag_backend.api.routes.carousels.deps import CarouselRepairRouteDeps
from rag_backend.api.routes.carousels.editorial_workflow_routes_support import (
    bump_resume_lock_version,
    ensure_no_artifact_mutation_in_progress,
)
from rag_backend.domain.constants.carousel_workflow import RUN_ACTION_COMPANY_FIX
from rag_backend.modules.editorial.public import (
    company_fix_needed,
    current_lock_version,
)
from rag_backend.modules.generation_queue import (
    WorkflowResumePayload,
    stage_workflow_resume,
)


async def queue_company_fix(
    deps: CarouselRepairRouteDeps, project_id: str, reviewer_id: str
) -> bool:
    """Queue the fix when a check holds a slide it can rewrite; False otherwise."""
    version = await current_lock_version(deps.db, project_id) or 1
    if not await company_fix_needed(deps.db, project_id, deps.workflow):
        return False
    await ensure_no_artifact_mutation_in_progress(deps.db, project_id)
    queued_version = await bump_resume_lock_version(deps.db, project_id, version)
    await stage_workflow_resume(
        deps.db,
        WorkflowResumePayload(
            project_id=project_id,
            action=RUN_ACTION_COMPANY_FIX,
            reviewer_id=reviewer_id,
        ),
        queued_version,
    )
    await deps.handlers.mark_resume_in_progress(deps.workflow, project_id)
    return True


__all__ = ["queue_company_fix"]
