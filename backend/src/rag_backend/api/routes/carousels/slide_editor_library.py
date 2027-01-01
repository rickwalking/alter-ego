"""``/carousels/{id}/editor/picture-choices``: another picture for a slide.

A person chooses among the pictures of this carousel, of other carousels of the same
company, the covers generated for them and their own photos, or sends one. The carousel keeps a copy, and the look of a
slide names it: nothing changes on a slide until that look is saved.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import ERR_IMAGE_NOT_FOUND
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.resource_access import may_open_carousel
from rag_backend.api.dependencies.roles import EditorUser
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.creator_assets import (
    get_creator_asset_service,
    normalize_upload_mime,
)
from rag_backend.api.routes.carousels.deps import get_carousel_repo
from rag_backend.api.routes.carousels.slide_editor_support import (
    REFUSALS,
    OpenCarouselDep,
    named_refusals,
)
from rag_backend.api.schemas.slide_picture import (
    KeptPictureResponse,
    PictureChoice,
    PictureChoicesResponse,
    PictureGroup,
    PictureRef,
    PictureSource,
)
from rag_backend.application.services.carousel.creator_asset_service import (
    CreatorAssetService,
)
from rag_backend.application.services.carousel.creator_asset_validation import (
    CreatorAssetUpload,
    CreatorAssetValidationError,
    validate_and_normalize_creator_asset,
)
from rag_backend.domain.constants.creator_asset import (
    CREATOR_ASSET_FILENAME_SUFFIX,
    CREATOR_ASSET_MAX_BYTES,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.domain.protocols import CarouselRepository
from rag_backend.modules.business_profile import (
    carousel_company_key,
    is_tenant_carousel,
    works_as_member,
)
from rag_backend.modules.editorial.public import SavedCovers, carousel_shelf
from rag_backend.modules.slide_editor.public import (
    PICTURE_ENOUGH,
    NewPicture,
    carousel_pictures,
    credit_of,
    keep_picture,
    picture_file,
    small_picture,
)

router = APIRouter(tags=["carousel-slide-editor"], responses=REFUSALS)

_PATH = "/{project_id}/editor/picture-choices"
_CAROUSELS_AT_ONCE = 4
_ROWS_AT_ONCE = 40
"""Carousels read to find some with pictures; many have none yet."""
_COVERS_AT_ONCE = 24
_LAST_OFFSET = 100_000


def get_generated_covers(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> SavedCovers:
    """The covers generated for earlier carousels."""
    return SavedCovers(session)


@dataclass(frozen=True)
class _Desk:
    """The open carousel, who chooses, and where the pictures are."""

    carousel: OpenCarouselDep
    user: EditorUser
    carousels: Annotated[CarouselRepository, Depends(get_carousel_repo)]
    photos: Annotated[CreatorAssetService, Depends(get_creator_asset_service)]
    covers: Annotated[SavedCovers, Depends(get_generated_covers)]

    async def photo_files(self) -> dict[str, Path]:
        """The person's own photos by id; none for the carousel of another company."""
        if is_tenant_carousel(self.carousel):
            return {}
        assets = await self.photos.list_library(self.user.to_entity(), None)
        found = {str(asset.id): self.photos.stored_file(asset) for asset in assets}
        return {name: file for name, file in found.items() if file is not None}

    async def stored_picture(self, name: str) -> Path | None:
        """One of the person's photos, or a generated cover this carousel may use."""
        photo = (await self.photo_files()).get(name)
        if photo is not None:
            return photo
        try:
            asset_id = UUID(name)
        except ValueError:
            return None
        cover = await self.covers.find(carousel_shelf(self.carousel), asset_id)
        return None if cover is None else self.photos.stored_file(cover)

    def shares(self, other: CarouselProject) -> bool:
        """Whether the pictures of ``other`` may be used here."""
        return carousel_company_key(other) == carousel_company_key(
            self.carousel
        ) and may_open_carousel(other, self.user)

    async def other_carousels(self, offset: int) -> list[CarouselProject]:
        """The next stored carousels, the newest first."""
        sees_all = self.user.to_entity().is_admin() or works_as_member()
        return await self.carousels.get_all_projects(
            query={
                "owner_id": None if sees_all else str(self.user.id),
                "order_by_created": True,
                "limit": _ROWS_AT_ONCE,
                "offset": offset,
            }
        )

    async def picture_of(
        self, ref: PictureRef
    ) -> tuple[Path | None, PhotoCredit | None]:
        """A picture this person may use here, with the credit kept beside it."""
        if ref.carousel_id is None:
            return await self.stored_picture(ref.name), None
        source: CarouselProject | None = self.carousel
        if ref.carousel_id != self.carousel.id:
            source = await self.carousels.get_project_by_id(ref.carousel_id)
        if source is None or not self.shares(source):
            return None, None
        return picture_file(source, ref.name), credit_of(source, ref.name)


DeskDep = Annotated[_Desk, Depends()]


def _choices(
    files: Iterable[tuple[str, Path]], carousel_id: UUID | None
) -> list[PictureChoice]:
    return [
        PictureChoice(carousel_id=carousel_id, name=name, small=small)
        for name, file in files
        if (small := small_picture(file)) is not None
    ]


def _of_carousel(carousel: CarouselProject, *, all_of_them: bool) -> PictureGroup:
    found = carousel_pictures(carousel, all_of_them=all_of_them)
    return PictureGroup(
        title=carousel.title or carousel.topic,
        pictures=_choices(((each.name, each.file) for each in found), carousel.id),
    )


async def _of_others(desk: _Desk, offset: int) -> PictureChoicesResponse:
    rows = await desk.other_carousels(offset)
    groups: list[PictureGroup] = []
    for read, row in enumerate(rows):
        if len(groups) == _CAROUSELS_AT_ONCE:
            return PictureChoicesResponse(groups=groups, next_offset=offset + read)
        if row.id == desk.carousel.id or not desk.shares(row):
            continue
        group = await asyncio.to_thread(_of_carousel, row, all_of_them=False)
        if group.pictures:
            groups.append(group)
    more = offset + len(rows) if len(rows) == _ROWS_AT_ONCE else None
    return PictureChoicesResponse(groups=groups, next_offset=more)


async def _covers(desk: _Desk, offset: int) -> PictureChoicesResponse:
    """The generated covers, newest first; hidden ones and other companies' stay out."""
    end = offset + _COVERS_AT_ONCE
    page = await desk.covers.newest(carousel_shelf(desk.carousel), range(offset, end))
    files = [(str(asset_id), file) for asset_id, file in page.files]
    pictures = await asyncio.to_thread(_choices, files, None)
    groups = [PictureGroup(title=None, pictures=pictures)] if pictures else []
    return PictureChoicesResponse(groups=groups, next_offset=end if page.more else None)


@router.get(_PATH, summary="Pictures to choose from for a slide")
async def picture_choices(
    source: PictureSource,
    desk: DeskDep,
    offset: Annotated[int, Query(ge=0, le=_LAST_OFFSET)] = 0,
) -> PictureChoicesResponse:
    """Small ones; other carousels and generated covers come a few at a time."""
    if source is PictureSource.OTHER_CAROUSELS:
        return await _of_others(desk, offset)
    if source is PictureSource.COVERS:
        return await _covers(desk, offset)
    if source is PictureSource.PHOTOS:
        files = (await desk.photo_files()).items()
        photos = await asyncio.to_thread(_choices, files, None)
        group = PictureGroup(title=None, pictures=photos)
    else:
        group = await asyncio.to_thread(_of_carousel, desk.carousel, all_of_them=True)
    return PictureChoicesResponse(groups=[group] if group.pictures else [])


async def _kept(carousel: CarouselProject, new: NewPicture) -> KeptPictureResponse:
    with named_refusals():
        picture = await asyncio.to_thread(keep_picture, carousel, new)
    return KeptPictureResponse(picture=picture, credit=new.credit)


@router.post(
    _PATH,
    summary="Keep a picture for a slide",
    responses={status.HTTP_404_NOT_FOUND: {"description": ERR_IMAGE_NOT_FOUND}},
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def choose_picture(
    request: Request, body: PictureRef, desk: DeskDep
) -> KeptPictureResponse:
    """Copy it to this carousel, so it stays when the other one changes or goes."""
    del request
    file, credit = await desk.picture_of(body)
    if file is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=ERR_IMAGE_NOT_FOUND)
    content = await asyncio.to_thread(file.read_bytes)
    return await _kept(desk.carousel, NewPicture(content, file.suffix, credit))


@router.post(
    f"{_PATH}/upload",
    summary="Send a picture for a slide",
    responses={status.HTTP_400_BAD_REQUEST: {"description": "Not a usable picture"}},
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def upload_picture(
    request: Request, file: UploadFile, carousel: OpenCarouselDep
) -> KeptPictureResponse:
    """A JPEG, PNG or WebP of up to 5 MB, written anew without its hidden data."""
    del request
    return await _kept(carousel, await sent_picture(file))


async def sent_picture(file: UploadFile) -> NewPicture:
    """A picture a person sent, written anew; 400 for anything else."""
    content = await file.read(CREATOR_ASSET_MAX_BYTES + 1)
    mime = normalize_upload_mime(file.content_type)
    sent = CreatorAssetUpload(content, mime, enough=PICTURE_ENOUGH)
    try:
        clean = await asyncio.to_thread(validate_and_normalize_creator_asset, sent)
    except CreatorAssetValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=exc.code) from exc
    return NewPicture(clean.webp_bytes, CREATOR_ASSET_FILENAME_SUFFIX)


__all__ = ["router", "sent_picture"]
