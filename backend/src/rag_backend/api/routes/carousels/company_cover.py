"""``/carousels/new-cover/editor``: a photo for the cover, before there is a carousel.

The addresses are the slide editor's, with ``new-cover`` in the place of the carousel. A
person of a company sends a photo or takes one of the free libraries, and says first
that they answer for its use. The company keeps it for a day; the carousel created with
its name gets a copy, and no other company finds it.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile, status

from rag_backend.api.dependencies.roles import EditorUser
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.creator_assets import (
    carousels_root,
    default_output_root,
)
from rag_backend.api.routes.carousels.slide_editor_library import sent_picture
from rag_backend.api.routes.carousels.slide_editor_photos import (
    PhotoWanted,
    found_photos,
    refuse_without_rights,
    taken_photo,
)
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    named_refusals,
)
from rag_backend.api.schemas.slide_picture import (
    FoundPhotosResponse,
    KeptCoverResponse,
    PhotoRef,
)
from rag_backend.domain.constants.creator_asset import ERR_CREATOR_ASSET_DECODE_FAILED
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import (
    CoverGoneError,
    CoverPhoto,
    refuse_cover_choice,
    working_company_key,
)
from rag_backend.modules.slide_editor.public import (
    CoverShelf,
    NewPicture,
    PhotoShelf,
    photo_shelf,
    small_picture,
    write_picture,
)

router = APIRouter(
    prefix="/new-cover/editor", tags=["carousel-slide-editor"], responses=REFUSALS
)

_NOT_A_PICTURE: dict[int | str, dict[str, object]] = {
    status.HTTP_400_BAD_REQUEST: {"description": "Not a usable picture"}
}


def _shelf() -> CoverShelf:
    """The covers the company of this request keeps."""
    return CoverShelf.of_company(carousels_root(), working_company_key())


def company_shelf(user: EditorUser) -> CoverShelf:
    """The same for a person who creates carousels; 422 in the personal studio."""
    del user
    refuse_cover_choice()
    return _shelf()


def answered_for(
    covers: Annotated[CoverShelf, Depends(company_shelf)],
    *,
    rights_known: Annotated[bool, Form()] = False,
) -> CoverShelf:
    """The same for somebody who answers for the photo they send."""
    with named_refusals():
        refuse_without_rights(rights_known=rights_known)
    return covers


@dataclass(frozen=True)
class _Desk:
    """Where the covers of the company are kept, and the free libraries."""

    covers: Annotated[CoverShelf, Depends(company_shelf)]
    photos: Annotated[PhotoShelf, Depends(photo_shelf)]


DeskDep = Annotated[_Desk, Depends()]


async def _kept(covers: CoverShelf, new: NewPicture) -> KeptCoverResponse:
    file = await asyncio.to_thread(covers.keep, new)
    small = await asyncio.to_thread(small_picture, file)
    if small is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail=ERR_CREATOR_ASSET_DECODE_FAILED
        )
    return KeptCoverResponse(picture=file.name, credit=new.credit, small=small)


@router.get("/photos", summary="Find photos for the cover of a new carousel")
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def find_cover_photos(
    request: Request, wanted: Annotated[PhotoWanted, Depends()], desk: DeskDep
) -> FoundPhotosResponse:
    """Photos of free libraries that may be changed and used by a company."""
    del request
    return await found_photos(desk.photos, wanted, asks_for_rights=True)


@router.post(
    "/photos",
    summary="Keep a photo of a free library for the cover of a new carousel",
    responses=_NOT_A_PICTURE,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def keep_cover_photo(
    request: Request, body: PhotoRef, desk: DeskDep
) -> KeptCoverResponse:
    """Copy it with its credit, as its licence is now."""
    del request
    with named_refusals():
        refuse_without_rights(rights_known=body.rights_known)
        return await _kept(desk.covers, await taken_photo(desk.photos, body))


@router.post(
    "/picture-choices/upload",
    summary="Send a photo for the cover of a new carousel",
    responses=_NOT_A_PICTURE,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def upload_cover_photo(
    request: Request,
    file: UploadFile,
    covers: Annotated[CoverShelf, Depends(answered_for)],
) -> KeptCoverResponse:
    """A JPEG, PNG or WebP of up to 5 MB, written anew without its hidden data."""
    del request
    return await _kept(covers, await sent_picture(file))


def chosen_cover(name: str | None) -> CoverPhoto | None:
    """The photo called ``name`` as the company keeps it.

    Raises ``CoverNotAChoiceError`` in the personal studio, and ``CoverGoneError`` for
    a name this company does not keep.
    """
    if name is None:
        return None
    refuse_cover_choice()
    found = _shelf().find(name)
    if found is None:
        raise CoverGoneError
    return CoverPhoto(picture=name, credit=found.credit)


def copy_cover(project: CarouselProject, cover: CoverPhoto | None) -> None:
    """Copy the photo to the folder of a new carousel, which then has one."""
    if cover is None:
        return
    found = _shelf().find(cover.picture)
    if found is None:
        raise CoverGoneError
    root = default_output_root(project)
    root.mkdir(parents=True, exist_ok=True)
    write_picture(root, found)
    project.output_dir = str(root)


__all__ = ["chosen_cover", "copy_cover", "router"]
