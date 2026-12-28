"""Refuse an approval while the files of the carousel are missing or out of date."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.carousel_files import CarouselFiles, carousel_files
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_BUILD_IN_PROGRESS,
    CONFLICT_CODE_CAROUSEL_REJECTED,
)
from rag_backend.domain.constants.carousel_republish import ERR_FILES_NOT_MADE
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_REJECTED,
)
from rag_backend.domain.models.carousel_conflict import (
    CarouselConflict,
    CarouselConflictError,
)
from rag_backend.modules.editorial.public import approval_facts


async def ensure_rendered_before_approve(
    db: AsyncSession, project_id: str, expected_version: int
) -> None:
    """Refuse an approve on a rejected carousel, or one without its present files.

    Only Retry brings a rejected carousel back (Pedro's decision, 2026-11-03):
    an approve at its version is ``carousel_rejected``; a stale one is left to
    the lock CAS. At final review, files under way or waiting to be made again are
    ``build_in_progress``; files that could not be made are ``files_not_made``.
    """
    found = await approval_facts(db, project_id)
    if found is None:
        return
    is_rejected = found.phase_status == PHASE_STATUS_REJECTED
    if is_rejected and found.lock_version == expected_version:
        raise CarouselConflictError(
            CarouselConflict.for_code(CONFLICT_CODE_CAROUSEL_REJECTED)
        )
    if found.current_phase != PHASE_FINAL_REVIEW:
        return
    files = carousel_files(found.status, found.needs_republish_since)
    if files is CarouselFiles.MISSING:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=ERR_FILES_NOT_MADE,
        )
    if files is not CarouselFiles.READY:
        raise CarouselConflictError(
            CarouselConflict.for_code(CONFLICT_CODE_BUILD_IN_PROGRESS)
        )


__all__ = ["ensure_rendered_before_approve"]
