"""Request and response bodies of asking for another picture on a slide."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from rag_backend.domain.constants.carousel import (
    IMAGE_STYLE_CINEMATIC,
    IMAGE_STYLE_COMIC_NEON,
    IMAGE_STYLE_DEFAULT,
    IMAGE_STYLE_FLAT_EDITORIAL,
    IMAGE_STYLE_HYPERREAL,
    IMAGE_STYLE_NEO_ANIME,
    IMAGE_STYLE_PHOTO_EDITORIAL,
    IMAGE_STYLE_POV_EDITORIAL,
)
from rag_backend.domain.models.slide_look import PictureName
from rag_backend.modules.slide_editor.public import (
    PICTURE_WISH_MAX_CHARS,
    PICTURE_WISH_MIN_CHARS,
    PictureMode,
    PictureRequest,
    RequestState,
)


class PictureStyle(StrEnum):
    """The styles a picture can be drawn in."""

    COMIC_NEON = IMAGE_STYLE_COMIC_NEON
    CINEMATIC = IMAGE_STYLE_CINEMATIC
    HYPERREAL = IMAGE_STYLE_HYPERREAL
    NEO_ANIME = IMAGE_STYLE_NEO_ANIME
    FLAT_EDITORIAL = IMAGE_STYLE_FLAT_EDITORIAL
    POV_EDITORIAL = IMAGE_STYLE_POV_EDITORIAL
    PHOTO_EDITORIAL = IMAGE_STYLE_PHOTO_EDITORIAL


class AskPictureBody(BaseModel):
    """What to draw on one slide.

    ``picture`` is the one chosen for the slide as the person sees it now; without it
    the slide shows its own.
    """

    model_config = ConfigDict(extra="forbid")

    slide_index: int = Field(ge=1)
    wish: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=PICTURE_WISH_MIN_CHARS,
            max_length=PICTURE_WISH_MAX_CHARS,
        ),
    ]
    style: PictureStyle
    picture: PictureName | None = None


class PictureRequestResponse(BaseModel):
    """What came of the newest request of one slide.

    ``small`` is an address that holds a small picture. ``said`` is what was not
    done, or a question back, in the words of whoever draws; ``problem`` names what went
    wrong.
    """

    id: UUID
    slide_index: int
    state: RequestState
    wish: str
    style: str
    mode: PictureMode | None
    said: str
    problem: str | None
    picture: str | None
    small: str | None

    @classmethod
    def of(cls, request: PictureRequest, small: str | None) -> PictureRequestResponse:
        """The request as the page shows it."""
        return cls(
            id=request.id,
            slide_index=request.slide_index,
            state=request.state,
            wish=request.wish,
            style=request.style,
            mode=request.mode,
            said=request.said,
            problem=request.problem,
            picture=request.picture,
            small=small,
        )


class PictureRequestsResponse(BaseModel):
    """The newest request of each slide, and how many pictures can still be asked.

    ``style`` is the one the carousel's own pictures are drawn in.
    """

    requests: list[PictureRequestResponse]
    left: int
    style: PictureStyle


def style_of(carousel_style: str) -> PictureStyle:
    """The style of the carousel, or the usual one when it is not offered any more."""
    known = carousel_style in set(PictureStyle)
    return PictureStyle(carousel_style if known else IMAGE_STYLE_DEFAULT)


__all__ = [
    "AskPictureBody",
    "PictureRequestResponse",
    "PictureRequestsResponse",
    "PictureStyle",
    "style_of",
]
