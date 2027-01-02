"""One search in every library of photos at once.

A library that is slow or fails is named and left out: the others are shown. A slow one
is still heard, so it answers at once when it is asked again. What was found is kept for
a day, as Pixabay asks for and as Openverse takes few searches.

It knows of no request and no open editor: whoever has a carousel can search here, take
a photo and keep it with ``keep_picture``. The person or the program that takes one for
a company answers for the rights of whoever is on it.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections import Counter, OrderedDict
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field

from rag_backend.application.services.carousel.creator_asset_validation import (
    CreatorAssetUpload,
    validate_and_normalize_creator_asset,
)
from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_FILENAME_SUFFIX
from rag_backend.modules.slide_editor.application.photo_print import (
    SmallPhoto,
    are_one_photo,
    small_photo,
)
from rag_backend.modules.slide_editor.application.photos import (
    FoundPhotos,
    PhotoLibrary,
    fetch_photo,
)
from rag_backend.modules.slide_editor.application.pictures import NewPicture
from rag_backend.modules.slide_editor.constants import (
    CODE_PHOTO_NOT_FREE,
    CODE_PHOTOS_UNREACHABLE,
    CODE_PHOTOS_USED_UP,
    PICTURE_ENOUGH,
)
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import Photo, PhotoSource
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords

_PATIENCE_SECONDS = 12.0
_KEPT_SECONDS = 86_400.0
_REST_SECONDS = 3_600.0
_KEPT_SEARCHES = 120
_PACE = {PhotoSource.NASA: 3, PhotoSource.CLEVELAND: 3}
"""A library about one field comes up more seldom than one about everything."""
_DRAWN = re.compile(
    r"\b(?:icon|logo|symbol|diagram|map|chart|graph|timeline|infographic|advert|stamp"
    r"|coat of arms|bras[aã]o|[ií]cone|mapa|gr[aá]fico|diagrama)s?\b",
    re.IGNORECASE,
)
_DRAWN_TYPE = "image/png"
"""Cameras do not write it: most of these files are drawings and screens."""
_SAME_NAME = 2
"""How many photos of one library may have the same name: series look alike."""
_asking: set[asyncio.Task[_Page | str]] = set()
"""Holds the questions under way, so that none is lost before its answer."""
_PLACE = re.compile(r"([a-z]+):(\d{1,6})")

Translate = Callable[[str], Awaitable[PhotoWords]]
Places = Mapping[PhotoSource, int]
_Key = tuple[PhotoSource, str, int]


@dataclass(frozen=True)
class ShownPhoto:
    """A photo with the library it is from and a small copy to look at."""

    source: PhotoSource
    photo: Photo
    small: SmallPhoto


@dataclass(frozen=True)
class SilentLibrary:
    """A library that gave nothing, and the code that says why."""

    source: PhotoSource
    why: str


@dataclass(frozen=True)
class MixedPhotos:
    """The photos of all libraries; ``after`` asks for more, None at the end."""

    photos: Sequence[ShownPhoto]
    after: str | None
    silent: Sequence[SilentLibrary]


@dataclass(frozen=True)
class PhotoSearch:
    """What a person looks for; ``after`` as the last answer said it.

    ``portuguese`` is None when nobody knows the language of the words: a person may
    type Portuguese on a page in English.
    """

    typed: str
    portuguese: bool | None = True
    source: PhotoSource | None = None
    after: str | None = None


@dataclass(frozen=True)
class _Page:
    photos: Sequence[ShownPhoto]
    next_offset: int | None


@dataclass
class PhotoMemory:
    """What was found lately, and which libraries take no search for a while."""

    now: Callable[[], float] = time.monotonic
    _pages: OrderedDict[_Key, tuple[float, _Page]] = field(default_factory=OrderedDict)
    _words: OrderedDict[str, PhotoWords] = field(default_factory=OrderedDict)
    _resting: dict[PhotoSource, float] = field(default_factory=dict)

    def page(self, key: _Key) -> _Page | None:
        """A page found less than a day ago."""
        until, page = self._pages.get(key, (0.0, None))
        return page if self.now() < until else None

    def keep(self, key: _Key, page: _Page) -> None:
        """Keep a page; the oldest one goes when there are many."""
        self._pages[key] = (self.now() + _KEPT_SECONDS, page)
        while len(self._pages) > _KEPT_SEARCHES:
            self._pages.popitem(last=False)

    def words(self, typed: str) -> PhotoWords | None:
        """What ``typed`` was in English."""
        return self._words.get(typed)

    def keep_words(self, words: PhotoWords) -> None:
        """Keep the English of a word."""
        self._words[words.own] = words
        while len(self._words) > _KEPT_SEARCHES:
            self._words.popitem(last=False)

    def rests(self, source: PhotoSource) -> bool:
        """Whether a library said that it takes no more searches for now."""
        return self.now() < self._resting.get(source, 0.0)

    def let_rest(self, source: PhotoSource) -> None:
        """Do not ask a library for a while."""
        self._resting[source] = self.now() + _REST_SECONDS


class PhotoShelf:
    """The libraries that are switched on."""

    def __init__(
        self,
        libraries: Mapping[PhotoSource, PhotoLibrary],
        translate: Translate,
        memory: PhotoMemory,
    ) -> None:
        self._libraries = libraries
        self._translate, self._memory = translate, memory

    @property
    def sources(self) -> tuple[PhotoSource, ...]:
        """The libraries a person can choose from."""
        return tuple(each for each in PhotoSource if each in self._libraries)

    async def take(self, source: PhotoSource, title: str) -> NewPicture:
        """A photo ready to keep, with its credit and under its licence of now.

        Raises ``EditorRefusalError`` when it may not be used or does not come, and
        ``CreatorAssetValidationError`` when the file is not a usable picture.
        """
        library = self._libraries.get(source)
        if library is None:
            raise EditorRefusalError(CODE_PHOTO_NOT_FREE)
        photo, content = await fetch_photo(library, title)
        sent = CreatorAssetUpload(content, photo.file.mime, enough=PICTURE_ENOUGH)
        clean = await asyncio.to_thread(validate_and_normalize_creator_asset, sent)
        return NewPicture(clean.webp_bytes, CREATOR_ASSET_FILENAME_SUFFIX, photo.credit)

    async def search(self, wanted: PhotoSearch) -> MixedPhotos:
        """The photos of every library, those that say the words first."""
        places = self._places(wanted)
        if not places:
            return MixedPhotos((), None, ())
        words = await self._words(wanted)
        answers = await asyncio.gather(
            *(self._page(source, words, at) for source, at in places.items())
        )
        pages: dict[PhotoSource, _Page] = {}
        silent: list[SilentLibrary] = []
        for source, answer in zip(places, answers, strict=True):
            if isinstance(answer, _Page):
                pages[source] = answer
            else:
                silent.append(SilentLibrary(source, answer))
        if not pages:
            raise EditorRefusalError(silent[0].why)
        after = {
            source: page.next_offset
            for source, page in pages.items()
            if page.next_offset is not None
        } | {
            each.source: places[each.source]
            for each in silent
            if each.why == CODE_PHOTOS_UNREACHABLE
        }
        return MixedPhotos(_mixed(pages, words), _written(after), silent)

    def _places(self, wanted: PhotoSearch) -> dict[PhotoSource, int]:
        """Where each library goes on; one that is not named has no more photos."""
        asked = [each for each in self.sources if wanted.source in {None, each}]
        if wanted.after is None:
            return dict.fromkeys(asked, 0)
        said = {found[1]: int(found[2]) for found in _PLACE.finditer(wanted.after)}
        return {each: said[each] for each in asked if each in said}

    async def _words(self, wanted: PhotoSearch) -> PhotoWords:
        if wanted.portuguese is False:
            return PhotoWords(wanted.typed, is_portuguese=False)
        known = self._memory.words(wanted.typed)
        if known is None:
            known = await self._translate(wanted.typed)
            if known.english is not None:
                self._memory.keep_words(known)
        if wanted.portuguese is None and not known.was_portuguese:
            return PhotoWords(wanted.typed, is_portuguese=False)
        return known

    async def _page(
        self, source: PhotoSource, words: PhotoWords, offset: int
    ) -> _Page | str:
        """A page of one library, or the code that says why there is none."""
        key = (source, f"{words.is_portuguese}|{words.own}|{words.english}", offset)
        if (kept := self._memory.page(key)) is not None:
            return kept
        if self._memory.rests(source):
            return CODE_PHOTOS_USED_UP
        asking = asyncio.create_task(self._ask(key, words))
        _asking.add(asking)
        asking.add_done_callback(_asking.discard)
        done, _ = await asyncio.wait({asking}, timeout=_PATIENCE_SECONDS)
        return asking.result() if done else CODE_PHOTOS_UNREACHABLE

    async def _ask(self, key: _Key, words: PhotoWords) -> _Page | str:
        """Ask one library and keep its answer, also one that comes too late."""
        source, _, offset = key
        try:
            found = await self._libraries[source].search(words, offset)
        except EditorRefusalError as refusal:
            if refusal.code == CODE_PHOTOS_USED_UP:
                self._memory.let_rest(source)
            return refusal.code
        page = await asyncio.to_thread(_shown, source, found)
        self._memory.keep(key, page)
        return page


def _shown(source: PhotoSource, found: FoundPhotos) -> _Page:
    """The photos whose small file is a picture."""
    photos = [
        ShownPhoto(source, photo, small)
        for photo in found.photos
        if (small := small_photo(photo.small)) is not None
    ]
    return _Page(photos, found.next_offset)


def _mixed(
    pages: Mapping[PhotoSource, _Page], words: PhotoWords
) -> tuple[ShownPhoto, ...]:
    """The libraries in turn, photos that say the words first, each photo once."""
    ranked = sorted(
        (
            (_is_beside(shown.photo, words), rank * _PACE.get(source, 1), order, shown)
            for order, (source, page) in enumerate(pages.items())
            for rank, shown in enumerate(_without_series(page.photos))
        ),
        key=lambda each: each[:3],
    )
    kept: list[ShownPhoto] = []
    for *_, shown in ranked:
        if not any(
            are_one_photo(shown.small.print, other.small.print) for other in kept
        ):
            kept.append(shown)
    return tuple(kept)


def _is_beside(photo: Photo, words: PhotoWords) -> bool:
    """Whether a photo may not be what was looked for, or is only a sign for it."""
    return is_drawn(photo) or not words.are_in(photo.about)


def is_drawn(photo: Photo) -> bool:
    """Whether its type or its name says that it is a drawing, a chart or a sign."""
    return photo.file.mime == _DRAWN_TYPE or _DRAWN.search(photo.name) is not None


def _without_series(photos: Sequence[ShownPhoto]) -> list[ShownPhoto]:
    """The first photos of each name."""
    seen: Counter[str] = Counter()
    kept: list[ShownPhoto] = []
    for shown in photos:
        seen[shown.photo.name] += 1
        if seen[shown.photo.name] <= _SAME_NAME:
            kept.append(shown)
    return kept


def _written(after: Places) -> str | None:
    return ",".join(f"{source}:{at}" for source, at in after.items()) or None


__all__ = [
    "MixedPhotos",
    "PhotoMemory",
    "PhotoSearch",
    "PhotoShelf",
    "ShownPhoto",
    "SilentLibrary",
    "is_drawn",
]
