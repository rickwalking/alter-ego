"""Slide 1 of an autopilot carousel when a monthly limit refused its new cover.

The least used saved cover of the carousel's company takes the place of the default
photo. Nothing is generated and no generation is recorded, so no limit counts it.

The write is the one of the automatic cover: the project lock, the lock-version CAS,
and an update that only matches while slide 1 still has no chosen cover. The owner's
row stays locked until it commits, so two carousels started together count each
other's cover and take different ones. A conflict is tried again after a short pause,
twice; the default photo is what stays when none goes through. Later gates do not ask
again, so giving up is logged with its reason.
"""

from __future__ import annotations

from asyncio import sleep
from dataclasses import dataclass
from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.cover_autoselect import (
    ProjectAtVersion,
    cover_baseline,
)
from rag_backend.domain.constants.carousel_autofix import (
    AUTOFIX_STATUS_CONFLICT,
    AUTOFIX_STATUS_FIXED,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_STATUS_IN_PROGRESS
from rag_backend.domain.constants.cover_autoselect import (
    REASON_AUTO_SELECT_COMPLETED,
    REASON_AUTO_SELECT_FAILED,
    REASON_AUTO_SELECT_NO_PROJECT,
    REASON_AUTO_SELECT_OWNER_COVER,
)
from rag_backend.domain.constants.saved_cover import (
    LOG_SAVED_COVER_FALLBACK,
    OUTCOME_SAVED_COVER_GAVE_UP,
    REASON_SAVED_COVER_NONE,
    REASON_SAVED_COVER_RUN_IN_PROGRESS,
)
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.domain.models.saved_cover import saved_slide_cover
from rag_backend.modules.editorial.infrastructure.carousel_cover_autoselect import (
    CoverAtBaseline,
    EditorialAutoCoverStore,
    SessionFactory,
    store_cover_if_unchanged,
)
from rag_backend.modules.editorial.infrastructure.saved_covers import SavedCovers

logger = structlog.get_logger(__name__)

_PAUSES_SECONDS = (0.5, 1.5)
_ENDED = {
    CarouselStatus.COMPLETED: REASON_AUTO_SELECT_COMPLETED,
    CarouselStatus.FAILED: REASON_AUTO_SELECT_FAILED,
}


@dataclass(frozen=True, kw_only=True)
class _Try:
    """The cover slide 1 took, or why it took none."""

    asset_id: UUID | None = None
    reason: str = ""


def _refusal(project: CarouselProject) -> str | None:
    """A chosen cover, or a workflow run or review that would miss the change."""
    if project.slide_cover is not None:
        return REASON_AUTO_SELECT_OWNER_COVER
    if project.status in _ENDED:
        return _ENDED[project.status]
    if project.phase_status == PHASE_STATUS_IN_PROGRESS:
        return REASON_SAVED_COVER_RUN_IN_PROGRESS
    return None


async def _store_least_used(session: AsyncSession, found: ProjectAtVersion) -> _Try:
    """The least used cover, stored under the owner's lock."""
    from rag_backend.modules.editorial.infrastructure.cover_generations import (
        SqlCoverGenerationRepository,
    )

    project = found.project
    await SqlCoverGenerationRepository(session).lock_owner(project.owner_id or "")
    covers = await SavedCovers(session).for_carousel(project)
    if not covers:
        return _Try(reason=REASON_SAVED_COVER_NONE)
    choice = CoverAtBaseline(
        project=project,
        cover=saved_slide_cover(covers[0]),
        expected_version=found.lock_version,
        baseline=cover_baseline(project),
    )
    status = await store_cover_if_unchanged(session, choice)
    if status == AUTOFIX_STATUS_FIXED:
        return _Try(asset_id=covers[0].id)
    return _Try(reason=status)


async def _try_once(sessions: SessionFactory, project_id: str) -> _Try:
    """One try on fresh reads; no lock is kept once it returns."""
    found = await EditorialAutoCoverStore(sessions).load(project_id)
    if found is None:
        return _Try(reason=REASON_AUTO_SELECT_NO_PROJECT)
    refusal = _refusal(found.project)
    if refusal is not None:
        return _Try(reason=refusal)
    async with sessions() as session:
        return await _store_least_used(session, found)


async def use_least_used_cover(
    sessions: SessionFactory, project_id: str
) -> UUID | None:
    """The saved cover slide 1 took, or None (logged) when the photo stays."""
    tried = await _try_once(sessions, project_id)
    for pause in _PAUSES_SECONDS:
        if tried.reason != AUTOFIX_STATUS_CONFLICT:
            break
        await sleep(pause)
        tried = await _try_once(sessions, project_id)
    if tried.asset_id is None:
        logger.info(
            LOG_SAVED_COVER_FALLBACK,
            outcome=OUTCOME_SAVED_COVER_GAVE_UP,
            reason=tried.reason,
            project_id=project_id,
        )
    return tried.asset_id


__all__ = ["use_least_used_cover"]
