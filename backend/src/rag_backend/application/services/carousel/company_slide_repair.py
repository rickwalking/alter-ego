"""Fix a company's held slides in the generation worker, then reopen the review.

The request that asked for the fix only queued it: a rewrite of several slides outlasts
the time a proxy waits for an answer. Whatever the fix does, the review opens again.
"""

from __future__ import annotations

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_repair import LOG_COMPANY_FIX_FAILED
from rag_backend.domain.constants.carousel_workflow import PHASE_STATUS_AWAITING_HUMAN
from rag_backend.domain.constants.content_feedback import (
    STATE_FIELD_CONTENT_ARTIFACTS_PARKED,
)
from rag_backend.domain.models.carousel_run import StaleRunEpochError
from rag_backend.modules.editorial.public import (
    CarouselProjectWriteOwner,
    run_company_slide_fix,
)

logger = structlog.get_logger()


async def _reopen_review(
    workflow: EditorialWorkflowService, project_id: str, db: AsyncSession
) -> CarouselWorkflowState:
    """Open the content review again.

    A write to the checkpoint drops the open review, and the page then offers no
    approval. Running the step again finds the saved slides, so no model is asked; a
    checkpoint without saved slides is not run again, since that would draft new ones.
    """
    state = await workflow.get_workflow_state(project_id) or {}
    saved = state.get(STATE_FIELD_CONTENT_ARTIFACTS_PARKED) is True
    if saved and await workflow.is_parked_before_node(project_id):
        return await workflow.redrive_pending_phase(project_id, db)
    await CarouselProjectWriteOwner(db).set_phase_status_and_commit(
        project_id, PHASE_STATUS_AWAITING_HUMAN
    )
    return {**state, "phase_status": PHASE_STATUS_AWAITING_HUMAN}


async def fix_company_slides(
    workflow: EditorialWorkflowService, project_id: str, db: AsyncSession
) -> CarouselWorkflowState:
    """Rewrite the held slides and hand the carousel back to its reviewer.

    A failed fix is logged and leaves the slides as they were. A run that lost the
    carousel to another one stops here and touches nothing.
    """
    try:
        await run_company_slide_fix(db, project_id, workflow)
    except StaleRunEpochError:
        raise
    except Exception:
        await db.rollback()
        logger.exception(LOG_COMPANY_FIX_FAILED, project_id=project_id)
    return await _reopen_review(workflow, project_id, db)


__all__ = ["fix_company_slides"]
