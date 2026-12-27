"""Request and response bodies of choosing a picture in the slide editor."""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from rag_backend.domain.models.slide_look import PictureName


class PictureSource(StrEnum):
    """Where to look for a picture."""

    THIS_CAROUSEL = "this_carousel"
    OTHER_CAROUSELS = "other_carousels"
    PHOTOS = "photos"


class PictureRef(BaseModel):
    """One picture: ``name`` within a carousel, or the id of a photo without one."""

    model_config = ConfigDict(extra="forbid")

    carousel_id: UUID | None = None
    name: str = Field(max_length=100)


class PictureChoice(PictureRef):
    """A picture to choose; ``small`` is an address that holds a small one."""

    small: str


class PictureGroup(BaseModel):
    """The pictures of one carousel, or the person's own photos without a title."""

    title: str | None
    pictures: list[PictureChoice]


class PictureChoicesResponse(BaseModel):
    """Pictures to choose from; ``next_offset`` asks for more, None at the end."""

    groups: list[PictureGroup]
    next_offset: int | None = None


class KeptPictureResponse(BaseModel):
    """The chosen picture, as the look of a slide names it."""

    picture: PictureName


__all__ = [
    "KeptPictureResponse",
    "PictureChoice",
    "PictureChoicesResponse",
    "PictureGroup",
    "PictureRef",
    "PictureSource",
]
