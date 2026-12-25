"""The saved cover chosen for slide 1 at create time.

``saved_cover`` runs before the project is inserted, so a cover that is unknown,
hidden, someone else's or another company's never leaves a carousel behind. The
library photo stays bound underneath: it is what slide 1 shows if the owner takes the
cover off later.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.saved_cover import ERR_SAVED_COVER_NOT_FOUND
from rag_backend.domain.models import CarouselProject, User
from rag_backend.domain.models.carousel_creator_asset import CarouselCreatorAsset
from rag_backend.modules.editorial.public import (
    SavedCoverChoice,
    SavedCovers,
    bind_saved_cover,
    request_shelf,
)


async def saved_cover(
    session: AsyncSession, user: User, asset_id: UUID | None
) -> CarouselCreatorAsset | None:
    """The chosen cover; 422 when the caller may not use it now."""
    if asset_id is None:
        return None
    found = await SavedCovers(session).find(request_shelf(user), asset_id)
    if found is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=ERR_SAVED_COVER_NOT_FOUND,
        )
    return found


async def with_saved_cover(
    session: AsyncSession,
    project: CarouselProject,
    asset: CarouselCreatorAsset | None,
) -> CarouselProject:
    """The carousel with the chosen cover on slide 1, if one was chosen."""
    if asset is None:
        return project
    return await bind_saved_cover(
        session, SavedCoverChoice(project=project, asset=asset)
    )


__all__ = ["saved_cover", "with_saved_cover"]
