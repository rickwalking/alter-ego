"""What a run knows about its found cover, and the ports that keep and make it."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.modules.autopilot.domain.found_cover import (
    CoverSubject,
    KeywordSet,
    PhotoFound,
)
from rag_backend.modules.autopilot.found_cover_constants import PHOTO_SWITCHES_MAX


class CoverChoice(StrEnum):
    """What the owner asked for on slide 1."""

    PHOTO = "photo"
    DESIGNED = "designed"
    OWN = "own"


@dataclass(frozen=True, kw_only=True)
class FoundCover:
    """The photos that fit, which of them is shown, and what the owner chose.

    ``choice`` is None until the owner chooses. ``photo`` is the photo ``shown`` counts
    to, once it was taken from its library.
    """

    topic_id: UUID
    keywords: tuple[KeywordSet, ...] = ()
    searched: bool = False
    photos: tuple[PhotoFound, ...] = ()
    shown: int = 0
    switches: int = 0
    choice: CoverChoice | None = None
    photo: SlideCover | None = None
    designed: SlideCover | None = None

    def offers_photo(self, on_slide: SlideCover | None) -> bool:
        """Whether slide 1 can change to a photo it does not show now."""
        if self.photo is None:
            return not self.searched
        if on_slide is None or on_slide.asset_id != self.photo.asset_id:
            return True
        left = len(self.photos) - self.shown - 1
        return left > 0 and self.switches < PHOTO_SWITCHES_MAX

    def with_other_photo(self, on_slide: SlideCover | None) -> FoundCover:
        """The next photo when slide 1 shows one already, else the one at hand."""
        chosen = replace(self, choice=CoverChoice.PHOTO)
        if self.photo is None or on_slide is None:
            return chosen
        if on_slide.asset_id != self.photo.asset_id:
            return chosen
        return replace(
            chosen, shown=self.shown + 1, switches=self.switches + 1, photo=None
        )


class FoundCoverStore(Protocol):
    """Keep what a run knows; each call is saved at once."""

    async def get(self, topic_id: UUID) -> FoundCover:
        """What is known, or an empty state."""
        ...

    async def shown_lately(self) -> frozenset[PhotoFound]:
        """The photos of the last covers."""
        ...

    async def save(self, found: FoundCover) -> None:
        """Keep the state."""
        ...


class CoverStudio(Protocol):
    """Turn a photo, a topic or a person into a stored cover."""

    async def take(self, photo: PhotoFound, owner_id: str) -> SlideCover | None:
        """The photo under its licence of now; None when it cannot be used."""
        ...

    async def draw(self, subject: CoverSubject) -> SlideCover:
        """The designed cover of the subject."""
        ...

    async def own_photo(self, owner_id: str) -> SlideCover | None:
        """The person's own photo; None for a company and who has none."""
        ...


__all__ = ["CoverChoice", "CoverStudio", "FoundCover", "FoundCoverStore"]
