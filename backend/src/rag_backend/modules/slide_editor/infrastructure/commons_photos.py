"""The photos of Wikimedia Commons, asked for by this server.

Commons learns the words that were searched and the address of this installation. It
never meets the person who searches: the small photos also come through here.
"""

from __future__ import annotations

import asyncio
import base64
import re
from collections.abc import Mapping
from typing import NotRequired
from urllib.parse import urlsplit

import httpx
import structlog
from pydantic import TypeAdapter, ValidationError
from typing_extensions import TypedDict

from rag_backend.domain.constants.creator_asset import (
    CREATOR_ASSET_MAX_BYTES,
    CREATOR_ASSET_MIME_JPEG,
    CREATOR_ASSET_MIME_PNG,
)
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.constants import CODE_PHOTOS_UNREACHABLE
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import (
    Photo,
    PhotoFile,
    PhotoTerms,
    credit_for,
    is_large_enough,
)

logger = structlog.get_logger(__name__)

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
_HOSTS = frozenset({"upload.wikimedia.org", "thumb.wikimedia.org"})
_AGENT = "CarouselStudioBot/1.0"
_ONLY_FREE = "filetype:bitmap haslicense:attribution|unrestricted"
_OPERATORS = re.compile(r'[:"|!~*?\\/<>{}\[\]()#]')
_LETTER = re.compile(r"\w")
_PER_PAGE = 24
_SMALL_WIDTH = 330
_SMALL_MAX_BYTES = 300_000
_SMALL_AT_ONCE = 4
_TYPES = (CREATOR_ASSET_MIME_JPEG, CREATOR_ASSET_MIME_PNG)
_TRIES = 5
_PAUSE_SECONDS = 1.0
_TIMEOUT = httpx.Timeout(15.0, connect=5.0)
_FIELDS = "LicenseShortName|Artist|Attribution|NonFree"
_LOG_FAILED = "commons_photos_failed"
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
    return Photo(page["title"], credit, "", PhotoFile(address, mime, size))


def _is_theirs(address: str) -> bool:
    parts = urlsplit(address)
    return parts.scheme == "https" and parts.netloc in _HOSTS


class CommonsPhotos:
    """A ``PhotoLibrary`` over the public API of Wikimedia Commons."""

    def __init__(self, contact: str) -> None:
        agent = f"{_AGENT} ({contact})" if contact else _AGENT
        self._headers = {"User-Agent": agent}

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            headers=self._headers, timeout=_TIMEOUT, trust_env=False
        )

    async def search(self, name: str, offset: int) -> FoundPhotos:
        """The photos found for ``name``, each with a small one to look at."""
        words = " ".join(_OPERATORS.sub(" ", name).split())
        if _LETTER.search(words) is None:
            return FoundPhotos((), None)
        asked = {
            **_IMAGE_INFO,
            "generator": "search",
            "gsrsearch": f"{_ONLY_FREE} {words}",
            "gsrnamespace": "6",
            "gsrlimit": str(_PER_PAGE),
            "gsroffset": str(offset),
            "iiurlwidth": str(_SMALL_WIDTH),
        }
        async with self._client() as client:
            answer = await _ask(client, asked)
            photos = (_photo(page) for page in _pages(answer))
            found = [photo for photo in photos if photo is not None]
            seen = await _with_small(client, found)
        return FoundPhotos(seen, answer.get("continue", _More()).get("gsroffset"))

    async def photo(self, title: str, width: int) -> Photo | None:
        """One photo about ``width`` wide; None when it may not be used."""
        asked = {**_IMAGE_INFO, "titles": title, "iiurlwidth": str(width)}
        async with self._client() as client:
            answer = await _ask(client, asked)
        return next((_photo(page) for page in _pages(answer)), None)

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        async with self._client() as client:
            try:
                return await _read(client, photo.file.address, CREATOR_ASSET_MAX_BYTES)
            except httpx.HTTPError as exc:
                raise _unreachable(type(exc).__name__) from exc


async def _ask(client: httpx.AsyncClient, asked: Mapping[str, str]) -> _Answer:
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
    raise _unreachable(said)


async def _with_small(
    client: httpx.AsyncClient, found: list[Photo]
) -> tuple[Photo, ...]:
    """The photos whose small one came."""
    turn = asyncio.Semaphore(_SMALL_AT_ONCE)

    async def _seen(photo: Photo) -> Photo | None:
        async with turn:
            try:
                small = await _read(client, photo.file.address, _SMALL_MAX_BYTES)
            except httpx.HTTPError:
                return None
        if small is None:
            return None
        coded = base64.b64encode(small).decode("ascii")
        shown = f"data:{photo.file.mime};base64,{coded}"
        return Photo(photo.title, photo.credit, shown, photo.file)

    seen = await asyncio.gather(*(_seen(each) for each in found))
    return tuple(each for each in seen if each is not None)


def _unreachable(why: str) -> EditorRefusalError:
    logger.warning(_LOG_FAILED, error=why)
    return EditorRefusalError(CODE_PHOTOS_UNREACHABLE)


async def _read(client: httpx.AsyncClient, address: str, most: int) -> bytes | None:
    """A file of Commons, from nowhere else; None when it is larger than ``most``."""
    if not _is_theirs(address):
        return None
    async with client.stream("GET", address) as response:
        response.raise_for_status()
        content = bytearray()
        async for part in response.aiter_bytes():
            content += part
            if len(content) > most:
                return None
    return bytes(content)


__all__ = ["COMMONS_API", "CommonsPhotos"]
