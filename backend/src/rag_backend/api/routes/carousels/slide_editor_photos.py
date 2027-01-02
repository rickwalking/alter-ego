"""``/carousels/{id}/editor/photos``: a photo of a real person or place for a slide.

Only photos whose licence allows them on a slide are found. The one chosen is kept with
its author, who is then named on the slide.
"""

from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass
from typing import Annotated, Literal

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
    SilentPhotoSource,
)
from rag_backend.application.services.carousel.creator_asset_validation import (
    CreatorAssetValidationError,
)
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.modules.business_profile import is_tenant_carousel
from rag_backend.modules.slide_editor.public import (
    CODE_RIGHTS_NOT_CONFIRMED,
    EditorRefusalError,
    NewPicture,
    PhotoSearch,
    PhotoShelf,
    PhotoSource,
    keep_picture,
    photo_shelf,
)

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)

_PATH = "/{project_id}/editor/photos"
_NAME_MAX_CHARS = 100
_AFTER_PATTERN = r"^[a-z]+:\d{1,5}(?:,[a-z]+:\d{1,5}){0,9}$"
"""Where each library goes on, as the last answer said it."""
_SMALL_URL = "data:image/webp;base64,"


@dataclass(frozen=True)
class _Desk:
    """The open carousel and the libraries its photos come from."""

    carousel: OpenCarouselDep
    shelf: Annotated[PhotoShelf, Depends(photo_shelf)]

    @property
    def asks_for_rights(self) -> bool:
        """Whether a person first says that they know about the rights."""
        return is_tenant_carousel(self.carousel)


@dataclass(frozen=True)
class PhotoWanted:
    """Who or what to look for, in which language, and where to go on."""

    name: Annotated[str, Query(min_length=2, max_length=_NAME_MAX_CHARS)]
    language: Literal["pt", "en"] = "pt"
    source: PhotoSource | None = None
    after: Annotated[str | None, Query(pattern=_AFTER_PATTERN)] = None

    def as_search(self) -> PhotoSearch:
        """The same for the libraries; on a page in English the words may be either."""
        portuguese = True if self.language == LANGUAGE_PT else None
        return PhotoSearch(self.name, portuguese, self.source, self.after)


DeskDep = Annotated[_Desk, Depends()]
SearchDep = Annotated[PhotoWanted, Depends()]


@router.get(_PATH, summary="Find photos of a real person or place")
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def find_photos(
    request: Request, wanted: SearchDep, desk: DeskDep
) -> FoundPhotosResponse:
    """Photos of free libraries that may be changed and used by a company."""
    del request
    return await found_photos(desk.shelf, wanted, asks_for_rights=desk.asks_for_rights)


async def found_photos(
    shelf: PhotoShelf, wanted: PhotoWanted, *, asks_for_rights: bool
) -> FoundPhotosResponse:
    """What the libraries have for ``wanted``, in the form the page shows."""
    with named_refusals():
        found = await shelf.search(wanted.as_search())
    return FoundPhotosResponse(
        photos=[
            PhotoChoice(
                source=each.source,
                title=each.photo.title,
                name=each.photo.name,
                small=_SMALL_URL + base64.b64encode(each.small.content).decode(),
                print=each.small.print,
                credit=each.photo.credit,
            )
            for each in found.photos
        ],
        after=found.after,
        sources=list(shelf.sources),
        silent=[
            SilentPhotoSource(source=each.source, why=each.why) for each in found.silent
        ],
        asks_for_rights=asks_for_rights,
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
        if desk.asks_for_rights:
            refuse_without_rights(rights_known=body.rights_known)
        new = await taken_photo(desk.shelf, body)
        picture = await asyncio.to_thread(keep_picture, desk.carousel, new)
    return KeptPictureResponse(picture=picture, credit=new.credit)


def refuse_without_rights(*, rights_known: bool) -> None:
    """Refuse a picture nobody answers for."""
    if not rights_known:
        raise EditorRefusalError(CODE_RIGHTS_NOT_CONFIRMED)


async def taken_photo(shelf: PhotoShelf, body: PhotoRef) -> NewPicture:
    """The photo with its credit, as its licence is now."""
    try:
        return await shelf.take(body.source, body.title)
    except CreatorAssetValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=exc.code) from exc


__all__ = [
    "PhotoWanted",
    "found_photos",
    "refuse_without_rights",
    "router",
    "taken_photo",
]
