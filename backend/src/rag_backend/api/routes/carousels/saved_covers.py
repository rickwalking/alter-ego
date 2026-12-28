"""The saved covers of the company the request works as.

Mounted before the CRUD router so ``/saved-covers`` is never read as a
``/{project_id}``. A cover that is unknown, someone else's or another company's is one
and the same 404, so an answer never tells that a cover exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import ERR_FORBIDDEN, ERR_NOT_AUTHENTICATED
from rag_backend.api.dependencies import require_editor_or_admin
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.picture_response import Picture, PictureResponse
from rag_backend.api.schemas.carousel_saved_cover import (
    SavedCoverListResponse,
    SavedCoverResponse,
    SavedCoverUpdateRequest,
)
from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_MEDIA_TYPE_WEBP
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.domain.constants.saved_cover import ERR_SAVED_COVER_NOT_FOUND
from rag_backend.domain.models import User
from rag_backend.domain.models.saved_cover import CoverShelf
from rag_backend.modules.editorial.public import SavedCovers, request_shelf

router = APIRouter()

_PATH = "/saved-covers"
_RESPONSES: dict[int | str, dict[str, object]] = {
    401: {"description": ERR_NOT_AUTHENTICATED},
    403: {"description": ERR_FORBIDDEN},
}
_ONE_RESPONSES: dict[int | str, dict[str, object]] = {
    **_RESPONSES,
    404: {"description": ERR_SAVED_COVER_NOT_FOUND},
}


@dataclass(frozen=True)
class SavedCoverContext:
    """The library and the part of it the caller may use."""

    covers: SavedCovers
    shelf: CoverShelf


def get_saved_cover_context(
    user: Annotated[User, Depends(require_editor_or_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> SavedCoverContext:
    """The covers of the company the request works as."""
    return SavedCoverContext(covers=SavedCovers(session), shelf=request_shelf(user))


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail=ERR_SAVED_COVER_NOT_FOUND
    )


@router.get(_PATH, responses=_RESPONSES)
async def list_saved_covers(
    ctx: Annotated[SavedCoverContext, Depends(get_saved_cover_context)],
) -> SavedCoverListResponse:
    """The covers generated for earlier carousels, least used first."""
    covers = await ctx.covers.visible(ctx.shelf)
    return SavedCoverListResponse(
        items=[
            SavedCoverResponse(
                asset_id=cover.asset_id,
                uses=cover.uses.count,
                created_at=cover.asset.created_at,
            )
            for cover in covers
        ]
    )


@router.get(f"{_PATH}/{{asset_id}}/image", responses=_ONE_RESPONSES)
async def saved_cover_image(
    asset_id: UUID,
    ctx: Annotated[SavedCoverContext, Depends(get_saved_cover_context)],
) -> FileResponse:
    """The picture of one saved cover."""
    path = await ctx.covers.image(ctx.shelf, asset_id)
    if path is None:
        raise _not_found()
    return PictureResponse(
        Picture(file=path, media_type=CREATOR_ASSET_MEDIA_TYPE_WEBP, never_changes=True)
    )


@router.patch(
    f"{_PATH}/{{asset_id}}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ONE_RESPONSES,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def update_saved_cover(
    request: Request,
    body: SavedCoverUpdateRequest,
    ctx: Annotated[SavedCoverContext, Depends(get_saved_cover_context)],
) -> None:
    """Hide a cover, or offer it again; carousels that use it keep it."""
    change = ctx.covers.hide if body.hidden else ctx.covers.show
    if not await change(ctx.shelf, UUID(request.path_params["asset_id"])):
        raise _not_found()


__all__ = ["get_saved_cover_context", "router"]
