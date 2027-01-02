"""The photos of Wikimedia Commons, asked for by this server.

Commons learns the words that were searched and the address of this installation. It
never meets the person who searches: the small photos also come through here.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Mapping
from itertools import chain, zip_longest
from typing import NotRequired

import httpx
from pydantic import TypeAdapter, ValidationError
from typing_extensions import TypedDict

from rag_backend.domain.constants.creator_asset import (
    CREATOR_ASSET_MIME_JPEG,
    CREATOR_ASSET_MIME_PNG,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.domain.photo import (
    Photo,
    PhotoFile,
    PhotoTerms,
    credit_for,
    is_large_enough,
    plain_words,
)
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from rag_backend.modules.slide_editor.infrastructure.photo_web import AGENT, PhotoWeb

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
_HOSTS = frozenset({"upload.wikimedia.org", "thumb.wikimedia.org"})
_ONLY_FREE = "filetype:bitmap haslicense:attribution|unrestricted filew:>719 fileh:>899"
_OPERATORS = re.compile(r'[:"|!~*?\\/<>{}\[\]()#]')
_LETTER = re.compile(r"\w")
_TITLE = re.compile(r"File:[^|#<>\[\]{}]+")
_PER_PAGE = 24
_SMALL_WIDTH = 330
_TYPES = (CREATOR_ASSET_MIME_JPEG, CREATOR_ASSET_MIME_PNG)
_TRIES = 5
_PAUSE_SECONDS = 1.0
_SECONDS = 15.0
_FIELDS = "LicenseShortName|Artist|Attribution|NonFree|ImageDescription|Categories"
_ABOUT_MAX_CHARS = 600
_NAME = "commons"
_IMAGE_INFO = {
    "action": "query",
    "format": "json",
    "formatversion": "2",
    "prop": "imageinfo",
    "iiprop": "url|size|mime|extmetadata",
    "iiextmetadatafilter": _FIELDS,
}


class _Value(TypedDict, total=False):
    value: str | int | float | bool


class _Info(TypedDict):
    url: str
    descriptionurl: str
    width: int
    height: int
    mime: str
    thumburl: NotRequired[str]
    extmetadata: NotRequired[dict[str, _Value]]


class _Page(TypedDict):
    title: str
    index: NotRequired[int]
    imageinfo: NotRequired[list[_Info]]


class _Query(TypedDict, total=False):
    pages: list[_Page]


class _More(TypedDict, total=False):
    gsroffset: int


class _Fault(TypedDict, total=False):
    code: str


_Answer = TypedDict(
    "_Answer", {"query": _Query, "continue": _More, "error": _Fault}, total=False
)
_ANSWER = TypeAdapter(_Answer)


def _pages(answer: _Answer) -> list[_Page]:
    pages = answer.get("query", _Query()).get("pages", [])
    return sorted(pages, key=lambda each: each.get("index", 0))


def _said(info: _Info, name: str) -> str:
    """What Commons says about a photo under ``name``."""
    return str(info.get("extmetadata", {}).get(name, _Value()).get("value", ""))


def _photo(page: _Page) -> Photo | None:
    """The photo of ``page``, when it may be used and is one a slide can show."""
    infos = page.get("imageinfo")
    if not infos:
        return None
    info = infos[0]
    size, mime = (info["width"], info["height"]), info["mime"]
    usable = mime in _TYPES and is_large_enough(size) and not _said(info, "NonFree")
    credit = credit_for(
        PhotoTerms(
            author=_said(info, "Artist"),
            wanted_credit=_said(info, "Attribution"),
            licence=_said(info, "LicenseShortName"),
            page=info["descriptionurl"],
        )
    )
    if credit is None or not usable:
        return None
    address = info.get("thumburl") or info["url"]
    file = PhotoFile(address, mime, size)
    return Photo(page["title"], credit, b"", file, _about(page["title"], info))


def _about(title: str, info: _Info) -> str:
    """The name of the photo, then what its page says about it and where it is filed."""
    said = plain_words(_said(info, "ImageDescription"))[:_ABOUT_MAX_CHARS]
    filed = _said(info, "Categories").replace("|", ", ")[:_ABOUT_MAX_CHARS]
    return f"{title}\n{said}\n{filed}".rstrip()


class CommonsPhotos:
    """A ``PhotoLibrary`` over the public API of Wikimedia Commons."""

    def __init__(self, contact: str) -> None:
        agent = f"{AGENT} ({contact})" if contact else AGENT
        self._web = PhotoWeb(_NAME, _HOSTS, {"User-Agent": agent}, _SECONDS)

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        """The photos found for ``words``, also in English, as many are named in it.

        A name is looked for as it is and in English in turn. Of a thing the English
        ones come first: "casa" finds places called Casa, "house" finds houses.
        """
        asked = dict.fromkeys(
            map(_searched, (words.abroad, words.in_english, words.own))
        )
        async with self._web.client() as client:
            answers = await asyncio.gather(
                *(self._found(client, each, offset) for each in asked if each),
                return_exceptions=True,
            )
        came = [each for each in answers if not isinstance(each, BaseException)]
        failed = [each for each in answers if isinstance(each, BaseException)]
        if failed and not came:
            raise failed[0]
        found = [each.photos for each in came]
        mixed = chain.from_iterable(zip_longest(*found) if words.is_name else found)
        once = {photo.title: photo for photo in mixed if photo is not None}
        seen = await self._web.with_small([
            (photo, photo.file.address) for photo in once.values()
        ])
        return FoundPhotos(
            seen, max((n for each in came if (n := each.next_offset)), default=None)
        )

    async def _found(
        self, client: httpx.AsyncClient, words: str, offset: int
    ) -> FoundPhotos:
        answer = await self._ask(
            client,
            {
                **_IMAGE_INFO,
                "generator": "search",
                "gsrsearch": f"{_ONLY_FREE} {words}",
                "gsrnamespace": "6",
                "gsrlimit": str(_PER_PAGE),
                "gsroffset": str(offset),
                "iiurlwidth": str(_SMALL_WIDTH),
            },
        )
        photos = [photo for page in _pages(answer) if (photo := _photo(page))]
        return FoundPhotos(photos, answer.get("continue", _More()).get("gsroffset"))

    async def photo(self, title: str, width: int) -> Photo | None:
        """One photo about ``width`` wide; None when it may not be used."""
        if _TITLE.fullmatch(title) is None:
            return None
        asked = {**_IMAGE_INFO, "titles": title, "iiurlwidth": str(width)}
        async with self._web.client() as client:
            answer = await self._ask(client, asked)
        return next((_photo(page) for page in _pages(answer)), None)

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        return await self._web.content(photo)

    async def _ask(
        self, client: httpx.AsyncClient, asked: Mapping[str, str]
    ) -> _Answer:
        """Ask again after a longer and longer pause: the search is often busy."""
        said = ""
        for turn in range(_TRIES):
            await asyncio.sleep(_PAUSE_SECONDS * turn)
            try:
                response = await client.get(COMMONS_API, params=asked)
                response.raise_for_status()
                answer = _ANSWER.validate_json(response.content)
            except (httpx.HTTPError, ValidationError) as exc:
                said = type(exc).__name__
                continue
            if "error" not in answer:
                return answer
            said = answer["error"].get("code", "")
        raise self._web.unreachable(said)


def _searched(words: str) -> str:
    """The words without the signs the search reads as orders; empty without any."""
    plain = " ".join(_OPERATORS.sub(" ", words).split())
    return plain if _LETTER.search(plain) else ""


__all__ = ["COMMONS_API", "CommonsPhotos"]
