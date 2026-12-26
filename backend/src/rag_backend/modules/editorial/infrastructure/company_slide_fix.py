"""The slide fixer for a company's carousel that a check holds at the content step.

The deterministic repair cannot change the voice of a slide, so a carousel held by a
low voice score had no way forward but a new draft of every slide. Here the failing
slides are rewritten one by one, with the fixer the autopilot uses. Personal carousels
keep the deterministic repair alone.

The generation worker runs the fix. No lock is held while a model works, the write is
refused when the carousel changed, and ``COMPANY_FIX_SECONDS`` ends the fix and keeps
the slides fixed by then.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_repair import (
    COMPANY_FIX_AGENT_NAME,
    COMPANY_FIX_SECONDS,
    COMPANY_FIX_TRACE_PHASE,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    PHASE_STATUS_AWAITING_HUMAN,
)
from rag_backend.domain.constants.langfuse_tracing import (
    TRACE_CONTENT_TYPE_CAROUSEL,
    TRACE_FIELD_AGENT_NAME,
    TRACE_FIELD_CONTENT_TYPE,
    TRACE_FIELD_PHASE,
    TRACE_FIELD_PROJECT_ID,
    TRACE_FIELD_USER_ID,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.monitoring_langfuse import propagate_attributes
from rag_backend.modules.business_profile import carousel_profile
from rag_backend.modules.editorial.infrastructure.carousel_automation import (
    EditorialWorkflowEngine,
)
from rag_backend.modules.editorial.infrastructure.carousel_slide_fix import (
    SlideFixReport,
    SlideFixRequest,
    run_slide_fix,
)


def _applies(project: CarouselProjectModel) -> bool:
    """A company's carousel at the content step."""
    if project.current_phase != PHASE_CONTENT:
        return False
    return carousel_profile(project).editorial.prompt_pack != PROMPT_PACK_LEGACY


async def company_fix_needed(
    db: AsyncSession, project_id: str, engine: EditorialWorkflowEngine
) -> bool:
    """A check holds a slide of a company's carousel that waits for a person."""
    from rag_backend.application.services.carousel.owner_autofix_source import (
        AutofixSourceRequest,
    )
    from rag_backend.application.services.carousel.slide_fix_service import (
        gate_selection,
    )
    from rag_backend.infrastructure.database.carousel_repository import (
        PostgresCarouselRepository,
    )

    project = await db.get(CarouselProjectModel, project_id, populate_existing=True)
    if project is None or project.phase_status != PHASE_STATUS_AWAITING_HUMAN:
        return False
    if not _applies(project):
        return False
    source = AutofixSourceRequest(
        repo=PostgresCarouselRepository(session=db),
        project_id=project_id,
        workflow=engine,
    )
    return bool((await gate_selection(source, PHASE_CONTENT)).targets)


async def run_company_slide_fix(
    db: AsyncSession, project_id: str, engine: EditorialWorkflowEngine
) -> SlideFixReport | None:
    """Fix the failing slides and store them; None where the fix does not apply."""
    project = await db.get(CarouselProjectModel, project_id, populate_existing=True)
    if project is None or not _applies(project):
        return None
    request = SlideFixRequest(
        session=db,
        project_id=project_id,
        expected_version=int(project.lock_version or 1),
        phase=PHASE_CONTENT,
        engine=engine,
        seconds=COMPANY_FIX_SECONDS,
    )
    metadata = {
        TRACE_FIELD_PROJECT_ID: project_id,
        TRACE_FIELD_PHASE: COMPANY_FIX_TRACE_PHASE,
        TRACE_FIELD_AGENT_NAME: COMPANY_FIX_AGENT_NAME,
        TRACE_FIELD_USER_ID: str(project.owner_id or ""),
        TRACE_FIELD_CONTENT_TYPE: TRACE_CONTENT_TYPE_CAROUSEL,
    }
    with propagate_attributes(metadata=metadata):
        return await run_slide_fix(request)


__all__ = ["company_fix_needed", "run_company_slide_fix"]
