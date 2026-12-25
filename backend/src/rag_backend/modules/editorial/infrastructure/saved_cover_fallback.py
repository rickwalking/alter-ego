"""Slide 1 of an autopilot carousel when a monthly limit refused its new cover.

The least used saved cover of the carousel's company takes the place of the default
photo. Nothing is generated and no generation is recorded, so no limit counts it.

The write is the one of the automatic cover: the project lock, the lock-version CAS,
and an update that only matches while slide 1 still has no chosen cover. The owner's
row stays locked until it commits, so two carousels started together count each
other's cover and take different ones. A conflict is tried again a few times; the
default photo is what stays when none goes through.
"""

from __future__ import annotations

from uuid import UUID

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
from rag_backend.domain.models import CarouselProject, CarouselStatus
from rag_backend.domain.models.saved_cover import saved_slide_cover
from rag_backend.modules.editorial.infrastructure.carousel_cover_autoselect import (
    CoverAtBaseline,
    EditorialAutoCoverStore,
    SessionFactory,
    store_cover_if_unchanged,
)
from rag_backend.modules.editorial.infrastructure.saved_covers import SavedCovers

_ATTEMPTS = 3
_ENDED = frozenset({CarouselStatus.COMPLETED, CarouselStatus.FAILED})


def _may_change(project: CarouselProject) -> bool:
    """No cover chosen, and no workflow run or review that would miss the change."""
    if project.slide_cover is not None or project.status in _ENDED:
        return False
    return project.phase_status != PHASE_STATUS_IN_PROGRESS


async def _attempt(
    session: AsyncSession, found: ProjectAtVersion
) -> tuple[str, UUID | None]:
    """The least used cover, stored; the write's status and the cover's id."""
    from rag_backend.modules.editorial.infrastructure.cover_generations import (
        SqlCoverGenerationRepository,
    )

    project = found.project
    await SqlCoverGenerationRepository(session).lock_owner(project.owner_id or "")
    covers = await SavedCovers(session).for_carousel(project)
    if not covers:
        return "", None
    choice = CoverAtBaseline(
        project=project,
        cover=saved_slide_cover(covers[0]),
        expected_version=found.lock_version,
        baseline=cover_baseline(project),
    )
    return await store_cover_if_unchanged(session, choice), covers[0].id


async def use_least_used_cover(
    sessions: SessionFactory, project_id: str
) -> UUID | None:
    """The saved cover slide 1 took, or None when the photo stays."""
    for _ in range(_ATTEMPTS):
        found = await EditorialAutoCoverStore(sessions).load(project_id)
        if found is None or not _may_change(found.project):
            return None
        async with sessions() as session:
            status, asset_id = await _attempt(session, found)
        if status == AUTOFIX_STATUS_FIXED:
            return asset_id
        if status != AUTOFIX_STATUS_CONFLICT:
            return None
    return None


__all__ = ["use_least_used_cover"]
