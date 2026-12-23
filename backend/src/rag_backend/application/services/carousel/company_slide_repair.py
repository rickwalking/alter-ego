"""Join a company's model fix to the answer of the deterministic repair."""

from __future__ import annotations

from dataclasses import dataclass, replace

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.carousel_repair_pipeline import (
    RepairSlideDiff,
)
from rag_backend.application.services.carousel.carousel_repair_service import (
    RepairResult,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.presentation_review_pipeline import (
    WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY,
)
from rag_backend.domain.constants.carousel_autofix import (
    AUTOFIX_STATUS_CONFLICT,
    AUTOFIX_STATUS_FIXED,
)
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_VERSION_CONFLICT,
)
from rag_backend.domain.constants.carousel_repair import REPAIR_STATUS_REPAIRED
from rag_backend.domain.constants.slide_fix import ISSUE_VOICE_SCORE_LOW
from rag_backend.domain.models.carousel_conflict import (
    CarouselConflict,
    CarouselConflictError,
)
from rag_backend.modules.editorial.public import (
    SlideFixReport,
    SlideFixSlideReport,
    run_company_slide_fix,
)


@dataclass(frozen=True)
class CompanySlideRepairDeps:
    """The request's session and the workflow engine bound to it."""

    db: AsyncSession
    workflow: EditorialWorkflowService


def _diff(slide: SlideFixSlideReport, report: SlideFixReport) -> RepairSlideDiff:
    """What the fixer cleared on one slide; a rewrite covers both languages.

    A slide that was only scored again has no attempt: its low score was cleared.
    """
    before = next(
        (
            attempt.rules_before
            for attempt in report.attempts
            if attempt.slide_index == slide.slide_index
        ),
        (ISSUE_VOICE_SCORE_LOW,),
    )
    return RepairSlideDiff(
        slide_index=slide.slide_index,
        locale=None,
        repaired_codes=tuple(code for code in before if code not in slide.rules),
        remaining_codes=slide.rules,
    )


def _joined(done: RepairResult, report: SlideFixReport) -> RepairResult:
    """Both repairs' changes; what the fixer still reports replaces the first count."""
    fixed = {slide.slide_index for slide in report.slides}
    earlier = (
        replace(diff, remaining_codes=()) if diff.slide_index in fixed else diff
        for diff in done.diffs
    )
    later = (_diff(slide, report) for slide in report.slides)
    return replace(done, diffs=(*earlier, *later))


async def repair_company_slides(
    deps: CompanySlideRepairDeps, project_id: str, done: RepairResult
) -> RepairResult:
    """Follow the deterministic repair ``done`` with the model fix, where it applies.

    Raises ``CarouselConflictError`` when the carousel changed meanwhile.
    """
    report = await run_company_slide_fix(deps.db, project_id, deps.workflow)
    if report is None:
        return done
    if report.status == AUTOFIX_STATUS_CONFLICT:
        raise CarouselConflictError(
            CarouselConflict.for_code(CONFLICT_CODE_VERSION_CONFLICT)
        )
    result = _joined(done, report)
    if report.status != AUTOFIX_STATUS_FIXED:
        return result
    state = await deps.workflow.get_workflow_state(project_id) or {}
    stored = state.get(WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY)
    return replace(
        result,
        status=REPAIR_STATUS_REPAIRED,
        report=dict(stored) if isinstance(stored, dict) else done.report,
        projection_updated=True,
        checkpoint_updated=True,
    )


__all__ = ["CompanySlideRepairDeps", "repair_company_slides"]
