"""Find photos for the cover of one run: search, look at them, keep those that fit."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

import structlog

from rag_backend.modules.autopilot.domain.found_cover import (
    CoverSubject,
    KeywordSet,
    Look,
    PhotoFound,
    PhotoSeen,
    best_first,
)
from rag_backend.modules.autopilot.found_cover_constants import (
    FIND_MAX_SECONDS,
    LOG_FOUND,
    LOG_FOUND_COVER,
    LOG_SEARCH_LOST,
    PHOTOS_KEPT_MAX,
    PHOTOS_LOOKED_AT_MAX,
)

logger = structlog.get_logger(__name__)


@dataclass(frozen=True, kw_only=True)
class PhotoQuery:
    """Searches to do; ``rare`` also asks the library that takes few of them."""

    searches: tuple[KeywordSet, ...]
    rare: bool = False


class CoverPhotos(Protocol):
    """The free libraries a program may search."""

    async def search(self, query: PhotoQuery) -> tuple[PhotoSeen, ...]:
        """Photos whose own title or tags say the searched words, each once."""
        ...


class CoverEye(Protocol):
    """The model that writes searches and looks at photos."""

    async def searches(self, subject: CoverSubject) -> tuple[KeywordSet, ...]:
        """Its own searches for the subject; none when it fails."""
        ...

    async def looks(
        self, subject: CoverSubject, photos: Sequence[PhotoSeen]
    ) -> tuple[Look, ...]:
        """What it sees on each photo; none when it fails or cannot see."""
        ...


class CoverFinder:
    """At most two rounds: the searches that were asked for, then the model's own."""

    def __init__(self, photos: CoverPhotos, eye: CoverEye) -> None:
        self._photos, self._eye = photos, eye

    async def find(self, subject: CoverSubject) -> tuple[PhotoFound, ...]:
        """The photos that may be the cover, best first; often none.

        A search that fails or takes too long counts as none: the run goes on.
        """
        try:
            async with asyncio.timeout(FIND_MAX_SECONDS):
                return await self._find(subject)
        except Exception as exc:
            logger.warning(
                LOG_FOUND_COVER,
                outcome=LOG_SEARCH_LOST,
                topic_id=subject.topic_id,
                error=type(exc).__name__,
            )
            return ()

    async def _find(self, subject: CoverSubject) -> tuple[PhotoFound, ...]:
        seen = set(subject.shown_lately)
        wished = subject.keywords
        first = wished or await self._eye.searches(subject)
        found = await self._round(subject, PhotoQuery(searches=first), seen)
        if found:
            return found
        last = await self._eye.searches(subject) if wished else first[:1]
        return await self._round(subject, PhotoQuery(searches=last, rare=True), seen)

    async def _round(
        self, subject: CoverSubject, query: PhotoQuery, seen: set[PhotoFound]
    ) -> tuple[PhotoFound, ...]:
        if not query.searches:
            return ()
        photos = [p for p in await self._photos.search(query) if p.found not in seen]
        photos = photos[:PHOTOS_LOOKED_AT_MAX]
        seen.update(photo.found for photo in photos)
        looks = await self._eye.looks(subject, photos) if photos else ()
        fit = best_first(looks, subject)[:PHOTOS_KEPT_MAX]
        logger.info(
            LOG_FOUND_COVER,
            outcome=LOG_FOUND,
            topic_id=subject.topic_id,
            looked_at=len(photos),
            fit=len(fit),
        )
        return tuple(photos[look.number - 1].found for look in fit)


__all__ = ["CoverEye", "CoverFinder", "CoverPhotos", "PhotoQuery"]
