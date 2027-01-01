"""Request and response bodies of choosing a picture in the slide editor."""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from rag_backend.domain.models.slide_look import PhotoCredit, PictureName
from rag_backend.modules.slide_editor.public import PhotoSource


class PictureSource(StrEnum):
    """Where to look for a picture."""

    THIS_CAROUSEL = "this_carousel"
    OTHER_CAROUSELS = "other_carousels"
    COVERS = "covers"
    PHOTOS = "photos"


class PictureRef(BaseModel):
    """One picture: ``name`` within a carousel, or the id of a photo or cover."""

    model_config = ConfigDict(extra="forbid")

    carousel_id: UUID | None = None
    name: str = Field(max_length=100)


class PictureChoice(PictureRef):
    """A picture to choose; ``small`` is an address that holds a small one."""

    small: str


class PictureGroup(BaseModel):
    """The pictures of one carousel; photos and generated covers have no title."""

    title: str | None
    pictures: list[PictureChoice]


class PictureChoicesResponse(BaseModel):
    """Pictures to choose from; ``next_offset`` asks for more, None at the end."""

    groups: list[PictureGroup]
    next_offset: int | None = None


class KeptPictureResponse(BaseModel):
    """The chosen picture, as the look of a slide names it."""

    picture: PictureName
    credit: PhotoCredit | None = None


class KeptCoverResponse(KeptPictureResponse):
    """A picture kept for a new carousel; ``small`` is an address that holds it."""

    small: str


class PhotoChoice(BaseModel):
    """A photo of others that may be used; ``small`` is an address that holds it.

    ``print`` tells the same photo again when another library has it too.
    """

    source: PhotoSource
    title: str
    name: str
    small: str
    print: str
    credit: PhotoCredit


class SilentPhotoSource(BaseModel):
    """A library that gave nothing this time, and the code that says why."""

    source: PhotoSource
    why: str


class FoundPhotosResponse(BaseModel):
    """Photos found for a name; ``after`` asks for more, None at the end.

    ``sources`` are the libraries to choose from. With ``asks_for_rights`` a person
    first says that they know about the rights of whoever is on the photo.
    """

    photos: list[PhotoChoice]
    after: str | None = None
    sources: list[PhotoSource]
    silent: list[SilentPhotoSource]
    asks_for_rights: bool


class PhotoRef(BaseModel):
    """One photo by the name its library gives it."""

    model_config = ConfigDict(extra="forbid")

    source: PhotoSource = PhotoSource.COMMONS
    title: str = Field(pattern=r"^[^|#<>\[\]{}]+$", max_length=250)
    rights_known: bool = False


__all__ = [
    "FoundPhotosResponse",
    "KeptCoverResponse",
    "KeptPictureResponse",
    "PhotoChoice",
    "PhotoRef",
    "PictureChoice",
    "PictureChoicesResponse",
    "PictureGroup",
    "PictureRef",
    "PictureSource",
    "SilentPhotoSource",
]
