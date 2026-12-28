"""``/carousels/{id}/editor/photos``: a photo of a real person or place for a slide.

Only photos whose licence allows them on a slide are found. The one chosen is kept with
its author, who is then named on the slide.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenCarouselDep,
    named_refusals,
)
from rag_backend.api.schemas.slide_picture import (
    FoundPhotosResponse,
    KeptPictureResponse,
    PhotoChoice,
    PhotoRef,
)
from rag_backend.application.services.carousel.creator_asset_validation import (
    CreatorAssetUpload,
    CreatorAssetValidationError,
    validate_and_normalize_creator_asset,
)
from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_FILENAME_SUFFIX
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.modules.business_profile import is_tenant_carousel
from rag_backend.modules.slide_editor.public import (
    CODE_RIGHTS_NOT_CONFIRMED,
    PICTURE_ENOUGH,
    EditorRefusalError,
    NewPicture,
    PhotoLibrary,
    fetch_photo,
    keep_picture,
    photo_library,
)

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)

_PATH = "/{project_id}/editor/photos"
_NAME_MAX_CHARS = 100
_LAST_OFFSET = 9_000


@dataclass(frozen=True)
class _Desk:
    """The open carousel and the library its photos come from."""

    carousel: OpenCarouselDep
    library: Annotated[PhotoLibrary, Depends(photo_library)]

    @property
    def asks_for_rights(self) -> bool:
        """Whether a person first says that they know about the rights."""
        return is_tenant_carousel(self.carousel)


@dataclass(frozen=True)
class _Search:
    """Who or what to look for, and how many photos were seen already."""

    name: Annotated[str, Query(min_length=2, max_length=_NAME_MAX_CHARS)]
    offset: Annotated[int, Query(ge=0, le=_LAST_OFFSET)] = 0


DeskDep = Annotated[_Desk, Depends()]
SearchDep = Annotated[_Search, Depends()]


@router.get(_PATH, summary="Find photos of a real person or place")
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def find_photos(
    request: Request, wanted: SearchDep, desk: DeskDep
) -> FoundPhotosResponse:
    """Photos of Wikimedia Commons that may be changed and used by a company."""
    del request
    with named_refusals():
        found = await desk.library.search(wanted.name, wanted.offset)
    return FoundPhotosResponse(
        photos=[
            PhotoChoice(title=each.title, small=each.small, credit=each.credit)
            for each in found.photos
        ],
        next_offset=found.next_offset,
        asks_for_rights=desk.asks_for_rights,
    )


@router.post(
    _PATH,
    summary="Keep a photo of a real person or place for a slide",
    responses={status.HTTP_400_BAD_REQUEST: {"description": "Not a usable picture"}},
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def keep_photo(
    request: Request, body: PhotoRef, desk: DeskDep
) -> KeptPictureResponse:
    """Copy it to the carousel with its credit, as its licence is now.

    A licence covers the photo and not the person on it, so somebody of a company says
    first that they know.
    """
    del request
    with named_refusals():
        if desk.asks_for_rights and not body.rights_known:
            raise EditorRefusalError(CODE_RIGHTS_NOT_CONFIRMED)
        photo, content = await fetch_photo(desk.library, body.title)
        sent = CreatorAssetUpload(content, photo.file.mime, enough=PICTURE_ENOUGH)
        try:
            clean = await asyncio.to_thread(validate_and_normalize_creator_asset, sent)
        except CreatorAssetValidationError as exc:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=exc.code) from exc
        new = NewPicture(clean.webp_bytes, CREATOR_ASSET_FILENAME_SUFFIX, photo.credit)
        picture = await asyncio.to_thread(keep_picture, desk.carousel, new)
    return KeptPictureResponse(picture=picture, credit=photo.credit)


__all__ = ["router"]
