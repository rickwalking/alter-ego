"""``CoverPhotos`` over the shelf of free libraries, for a program."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from itertools import chain, zip_longest

import structlog

from rag_backend.modules.autopilot.application.cover_finder import PhotoQuery
from rag_backend.modules.autopilot.domain.found_cover import (
    KeywordSet,
    PhotoFound,
    PhotoSeen,
)
from rag_backend.modules.autopilot.found_cover_constants import (
    LIBRARY_PAUSE_SECONDS,
    LIBRARY_TRIES,
    LOG_FOUND_COVER,
    LOG_LIBRARY_SILENT,
    PHOTOS_PER_SEARCH,
)
from rag_backend.modules.slide_editor.public import (
    CODE_PHOTOS_UNREACHABLE,
    EditorRefusalError,
    PhotoSearch,
    PhotoShelf,
    PhotoSource,
    PhotoWords,
    ShownPhoto,
    is_drawn,
)

logger = structlog.get_logger(__name__)

_OFTEN = (PhotoSource.COMMONS, PhotoSource.PEXELS)
_RARE = (PhotoSource.OPENVERSE,)


class ShelfCoverPhotos:
    """One library and one search after the other: nobody waits at a screen."""

    def __init__(self, shelf: PhotoShelf) -> None:
        self._shelf = shelf

    async def search(self, query: PhotoQuery) -> tuple[PhotoSeen, ...]:
        """The first photos of each search in turn."""
        found = [await self._often(words) for words in query.searches]
        if query.rare:
            found.insert(
                0, await self._each(_RARE, query.searches[0].en, query.searches[0])
            )
        return _in_turn(found)

    async def _often(self, words: KeywordSet) -> list[PhotoSeen]:
        photos = await self._each(_OFTEN, words.en, words)
        if photos or words.pt.casefold() == words.en.casefold():
            return photos
        return await self._each(_OFTEN, words.pt, words)

    async def _each(
        self, sources: Iterable[PhotoSource], typed: str, words: KeywordSet
    ) -> list[PhotoSeen]:
        there = [each for each in sources if each in self._shelf.sources]
        said = PhotoWords(words.pt, words.en)
        found = [
            await self._ask(PhotoSearch(typed, portuguese=False, source=s))
            for s in there
        ]
        fit = (
            [p for p in photos if _says(p, said)][:PHOTOS_PER_SEARCH]
            for photos in found
        )
        return [_seen(photo) for photo in chain.from_iterable(fit)]

    async def _ask(
        self, wanted: PhotoSearch, tries: int = LIBRARY_TRIES
    ) -> tuple[ShownPhoto, ...]:
        """The photos of one library; a busy one is asked once more after a pause."""
        try:
            return tuple((await self._shelf.search(wanted)).photos)
        except EditorRefusalError as refusal:
            if refusal.code == CODE_PHOTOS_UNREACHABLE and tries > 1:
                await asyncio.sleep(LIBRARY_PAUSE_SECONDS)
                return await self._ask(wanted, tries - 1)
            logger.info(
                LOG_FOUND_COVER,
                outcome=LOG_LIBRARY_SILENT,
                library=wanted.source,
                why=refusal.code,
            )
            return ()


def _says(shown: ShownPhoto, words: PhotoWords) -> bool:
    """Whether the library calls it a photo of what was searched."""
    return words.are_in(shown.photo.about) and not is_drawn(shown.photo)


def _seen(shown: ShownPhoto) -> PhotoSeen:
    return PhotoSeen(
        found=PhotoFound(source=shown.source.value, title=shown.photo.title),
        about=shown.photo.about,
        small=shown.photo.small,
    )


def _in_turn(found: list[list[PhotoSeen]]) -> tuple[PhotoSeen, ...]:
    """The first of every search, then the second ones; each photo once."""
    kept: dict[PhotoFound, PhotoSeen] = {}
    for row in zip_longest(*found):
        for photo in row:
            if photo is not None:
                kept.setdefault(photo.found, photo)
    return tuple(kept.values())


__all__ = ["ShelfCoverPhotos"]
