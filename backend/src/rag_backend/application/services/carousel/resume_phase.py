"""What one background run of the workflow does: its inputs and its phase."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel import resume_persona
from rag_backend.application.services.carousel.company_slide_repair import (
    fix_company_slides,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    RUN_ACTION_COMPANY_FIX,
    RUN_ACTION_REDRIVE,
)


@dataclass(frozen=True)
class BackgroundResumeParams:
    """Inputs for a review resume, a parked-node re-drive or a company's slide fix."""

    project_id: str
    action: str
    reviewer_id: str
    feedback: str | None
    project_title: str
    structured_feedback: dict[str, object] | None


async def run_phase(
    service: EditorialWorkflowService,
    params: BackgroundResumeParams,
    db: AsyncSession,
) -> CarouselWorkflowState:
    """Apply the review decision, re-run the parked node, or fix a company's slides.

    The re-driven phase drafts and scores with the project's persona too.
    """
    if params.action == RUN_ACTION_COMPANY_FIX:
        return await fix_company_slides(service, params.project_id, db)
    persona = await resume_persona.load_project_persona(db, params.project_id)
    if params.action == RUN_ACTION_REDRIVE:
        return await service.redrive_pending_phase(params.project_id, db, persona)
    return await service.resume_workflow(
        ResumeWorkflowInput(
            project_id=params.project_id,
            action=params.action,
            reviewer_id=params.reviewer_id,
            feedback=params.feedback,
            db=db,
            persona=persona,
            project_title=params.project_title,
            structured_feedback=params.structured_feedback,
        ),
    )


__all__ = ["BackgroundResumeParams", "run_phase"]
