"""Join a company's model fix to the answer of the deterministic repair."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.carousel_repair_pipeline import (
    RepairSlideDiff,
)
from rag_backend.application.services.carousel.carousel_repair_service import (
    RepairResult,
)
from rag_backend.application.services.carousel.claims_gate import add_claims
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.owner_autofix_lock import (
    AutofixConflictError,
    LockedWrite,
    write_locked,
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
from rag_backend.domain.constants.carousel_repair import (
    LOG_COMPANY_REVIEW_NOT_REOPENED,
    REPAIR_STATUS_REPAIRED,
)
from rag_backend.domain.constants.content_feedback import (
    STATE_FIELD_CONTENT_ARTIFACTS_PARKED,
)
from rag_backend.domain.constants.persona import VOICE_MATCH_MIN_SCORE
from rag_backend.domain.constants.slide_fix import ISSUE_VOICE_SCORE_LOW
from rag_backend.domain.models.carousel_conflict import (
    CarouselConflict,
    CarouselConflictError,
)
from rag_backend.modules.editorial.public import (
    SlideFixReport,
    SlideFixSlideReport,
    current_lock_version,
    run_company_slide_fix,
)

logger = structlog.get_logger()


@dataclass(frozen=True)
class CompanySlideRepairDeps:
    """The request's session and the workflow engine bound to it."""

    db: AsyncSession
    workflow: EditorialWorkflowService


def _diff(slide: SlideFixSlideReport, report: SlideFixReport) -> RepairSlideDiff:
    """What the fixer cleared on one slide; a rewrite covers both languages.

    A slide that was not saved still fails what it failed before. One whose new copy
    the judge could not score is still held by a low old score.
    """
    attempts = (
        each for each in report.attempts if each.slide_index == slide.slide_index
    )
    first = next(attempts, None)
    if not slide.saved:
        before = slide.rules if first is None else first.rules_before
        return RepairSlideDiff(slide.slide_index, None, remaining_codes=before)
    before = (ISSUE_VOICE_SCORE_LOW,) if first is None else first.rules_before
    low = slide.score is not None and slide.score < VOICE_MATCH_MIN_SCORE
    held = (ISSUE_VOICE_SCORE_LOW,) if slide.unscored_ticks and low else ()
    left = tuple(dict.fromkeys((*slide.rules, *held)))
    return RepairSlideDiff(
        slide_index=slide.slide_index,
        locale=None,
        repaired_codes=tuple(code for code in before if code not in left),
        remaining_codes=left,
        rewritten=True,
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


async def _reopen_review(
    deps: CompanySlideRepairDeps, project_id: str, version: int
) -> None:
    """Open the content review again when saving the slides closed it.

    A write to the checkpoint drops the open review, and the page then offers no
    approval. Running the step again finds the saved slides, so no model is asked.
    Whoever moved the carousel past ``version`` meanwhile owns it, and is left alone.
    """
    state = await deps.workflow.get_workflow_state(project_id) or {}
    if state.get(STATE_FIELD_CONTENT_ARTIFACTS_PARKED) is not True:
        return
    if not await deps.workflow.is_parked_before_node(project_id):
        return
    target = LockedWrite(project_id=project_id, expected_version=version)
    try:
        await write_locked(
            deps.db,
            target,
            lambda: deps.workflow.redrive_pending_phase(project_id, deps.db),
        )
    except AutofixConflictError:
        logger.info(LOG_COMPANY_REVIEW_NOT_REOPENED, project_id=project_id)


def _report_of(state: Mapping[str, object], done: RepairResult) -> dict[str, object]:
    """The stored validation report, with the claim rules the approval checks."""
    stored = state.get(WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY)
    report = dict(stored) if isinstance(stored, dict) else done.report
    updates: dict[str, object] = {WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY: report}
    add_claims(state, updates)
    checked = updates[WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY]
    return dict(checked) if isinstance(checked, dict) else report


async def repair_company_slides(
    deps: CompanySlideRepairDeps, project_id: str, done: RepairResult
) -> RepairResult:
    """Follow the deterministic repair ``done`` with the model fix, where it applies.

    Raises ``CarouselConflictError`` when the carousel changed meanwhile.
    """
    version = await current_lock_version(deps.db, project_id) or 1
    report = await run_company_slide_fix(deps.db, project_id, deps.workflow)
    if report is None:
        return done
    if report.status == AUTOFIX_STATUS_CONFLICT:
        raise CarouselConflictError(
            CarouselConflict.for_code(CONFLICT_CODE_VERSION_CONFLICT)
        )
    saved = report.status == AUTOFIX_STATUS_FIXED
    await _reopen_review(deps, project_id, version + int(saved))
    state = await deps.workflow.get_workflow_state(project_id) or {}
    result = replace(_joined(done, report), report=_report_of(state, done))
    if not saved:
        return result
    return replace(
        result,
        status=REPAIR_STATUS_REPAIRED,
        projection_updated=True,
        checkpoint_updated=True,
    )


__all__ = ["CompanySlideRepairDeps", "repair_company_slides"]
