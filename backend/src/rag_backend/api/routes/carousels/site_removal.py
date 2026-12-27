"""Take a published carousel off the site; the carousel itself stays."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import (
    ERR_CAROUSEL_NOT_FOUND,
    ERR_FORBIDDEN,
    ERR_NOT_AUTHENTICATED,
    ERR_NOT_FOUND,
)
from rag_backend.api.dependencies import require_editor_or_admin
from rag_backend.api.dependencies.carousel_access import (
    get_carousel_project_for_domain_user,
    reload_carousel_project,
)
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.schemas import CarouselProjectResponse
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.domain.models import User
from rag_backend.modules.publishing import take_off_the_site

router = APIRouter()


@dataclass(frozen=True)
class _Caller:
    user: User
    db: AsyncSession


def get_site_removal_caller(
    user: Annotated[User, Depends(require_editor_or_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> _Caller:
    """The person who asks and the request's session."""
    return _Caller(user=user, db=db)


@router.post(
    "/{project_id}/unpublish",
    responses={
        401: {"description": ERR_NOT_AUTHENTICATED},
        403: {"description": ERR_FORBIDDEN},
        404: {"description": ERR_NOT_FOUND},
    },
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def unpublish_carousel(
    request: Request,
    project_id: UUID,
    caller: Annotated[_Caller, Depends(get_site_removal_caller)],
) -> CarouselProjectResponse:
    """Hide the carousel from the site. One that is not there stays as it is."""
    user, db = caller.user, caller.db
    await get_carousel_project_for_domain_user(db, project_id, user)
    if await take_off_the_site(db, str(project_id), str(user.id)):
        await db.commit()
    project = await reload_carousel_project(db, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=ERR_CAROUSEL_NOT_FOUND)
    return CarouselProjectResponse.model_validate(project)
