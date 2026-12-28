"""One picture a person asks for on one slide, from the wish to the drawn file."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from rag_backend.modules.slide_editor.constants import (
    OPEN_REQUESTS,
    PictureMode,
    RequestState,
)


@dataclass(frozen=True, kw_only=True)
class PictureRequest:
    """What was asked and what came of it.

    ``source`` is the picture the slide showed, by its place among the carousel's
    pictures, when it was drawn for this carousel. ``scene`` is what the new picture
    shows, ``said`` what could not be done or is asked back, and ``picture`` the name a
    look gives it.
    """

    id: UUID
    project_id: str
    slide_index: int
    user_id: str | None
    state: RequestState
    wish: str
    style: str
    created_at: datetime
    beat_at: datetime
    source: str | None = None
    mode: PictureMode | None = None
    scene: str = ""
    said: str = ""
    picture: str | None = None
    problem: str | None = None

    @property
    def open(self) -> bool:
        """Whether the picture is still being made."""
        return self.state in OPEN_REQUESTS


@dataclass(frozen=True, kw_only=True)
class PictureStep:
    """Where a request goes next; what is None stays as it is."""

    state: RequestState
    mode: PictureMode | None = None
    scene: str | None = None
    said: str | None = None
    picture: str | None = None
    problem: str | None = None


@dataclass(frozen=True, kw_only=True)
class SlideWish:
    """What whoever draws the slide is told about it."""

    wish: str
    texts: tuple[str, ...]
    shows: str
    direction: str
    can_change: bool
    style: str


@dataclass(frozen=True)
class WishReading:
    """How the wish was understood; ``mode`` None asks the person back."""

    mode: PictureMode | None
    scene: str = ""
    said: str = ""


__all__ = ["PictureRequest", "PictureStep", "SlideWish", "WishReading"]
