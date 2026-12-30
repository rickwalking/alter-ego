"""Pexels and Pixabay: photos of today's life, each with a key of this installation.

Both let a photo be changed and used by a company, and forbid to suggest that somebody
on it supports something. Pexels asks for the photographer's name where it is possible.
"""

from __future__ import annotations

from typing import NotRequired

import httpx
from pydantic import OnErrorOmit, SecretStr, TypeAdapter
from typing_extensions import TypedDict

from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_MIME_JPEG
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.domain.photo import (
    Photo,
    PhotoFile,
    PhotoTerms,
    credit_for,
    is_large_enough,
)
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from rag_backend.modules.slide_editor.infrastructure.photo_web import PhotoWeb

PEXELS = "https://api.pexels.com/v1/"
PIXABAY = "https://pixabay.com/api/"
_PEXELS_HOSTS = frozenset({"images.pexels.com"})
_PIXABAY_HOSTS = frozenset({"cdn.pixabay.com", "pixabay.com"})
_PEXELS_NAME, _PIXABAY_NAME = "Pexels", "Pixabay"
_PEXELS_PER_PAGE, _PIXABAY_PER_PAGE = 24, 30
_PIXABAY_LAST = 500
"""Pixabay gives no more photos than these for one search."""
_LONGEST_WORDS = 100
_USUAL_WIDTH = 1920
_PIXABAY_LONGEST = 1280


class _Sources(TypedDict):
    original: str
    medium: str


class _PexelsPhoto(TypedDict):
    id: int
    width: int
    height: int
    url: str
    photographer: str
    alt: NotRequired[str | None]
    src: _Sources


class _PexelsPage(TypedDict):
    photos: list[OnErrorOmit[_PexelsPhoto]]
    next_page: NotRequired[str]


class _PixabayPhoto(TypedDict):
    id: int
    pageURL: str
    tags: str
    user: str
    webformatURL: str
    largeImageURL: str
    imageWidth: int
    imageHeight: int


class _PixabayPage(TypedDict):
    totalHits: int
    hits: list[OnErrorOmit[_PixabayPhoto]]


_PEXELS_ONE, _PEXELS_PAGE = TypeAdapter(_PexelsPhoto), TypeAdapter(_PexelsPage)
_PIXABAY_PAGE = TypeAdapter(_PixabayPage)


def _shrunk(size: tuple[int, int], longest: int) -> tuple[int, int]:
    """The size of a photo whose longer side is made ``longest``."""
    part = min(1.0, longest / max(size))
    return int(size[0] * part), int(size[1] * part)


def _from_pexels(found: _PexelsPhoto, width: int) -> Photo | None:
    size = found["width"], found["height"]
    author, page = found["photographer"], found["url"]
    credit = credit_for(PhotoTerms(author, "", _PEXELS_NAME, page, _PEXELS_NAME))
    if credit is None or not is_large_enough(size):
        return None
    small_enough = f"?auto=compress&cs=tinysrgb&fit=max&w={width}&h={width * 5 // 4}"
    address = f"{found['src']['original']}{small_enough}"
    file = PhotoFile(address, CREATOR_ASSET_MIME_JPEG, size)
    return Photo(str(found["id"]), credit, b"", file, found.get("alt") or "")


class PexelsPhotos:
    """A ``PhotoLibrary`` over the API of Pexels."""

    def __init__(self, key: SecretStr) -> None:
        self._web = PhotoWeb(_PEXELS_NAME, _PEXELS_HOSTS)
        self._key = key

    def _question(self, path: str, asked: dict[str, str]) -> httpx.Request:
        """The key goes with a question only, never with the address of a file."""
        headers = {"Authorization": self._key.get_secret_value()}
        return httpx.Request("GET", f"{PEXELS}{path}", params=asked, headers=headers)

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        """The photos found for ``words``; ``offset`` counts pages."""
        asked = {
            "query": words.own,
            "per_page": str(_PEXELS_PER_PAGE),
            "page": str(offset + 1),
        }
        if words.is_portuguese:
            asked["locale"] = "pt-BR"
        found = await self._web.ask(self._question("search", asked), _PEXELS_PAGE)
        if found is None:
            return FoundPhotos((), None)
        photos = [
            (photo, each["src"]["medium"])
            for each in found["photos"]
            if (photo := _from_pexels(each, _USUAL_WIDTH))
        ]
        seen = await self._web.with_small(photos)
        return FoundPhotos(seen, offset + 1 if found.get("next_page") else None)

    async def photo(self, title: str, width: int) -> Photo | None:
        """One photo about ``width`` wide; None when it may not be used."""
        if not title.isdecimal():
            return None
        found = await self._web.ask(self._question(f"photos/{title}", {}), _PEXELS_ONE)
        return _from_pexels(found, width) if found else None

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        return await self._web.content(photo)


def _from_pixabay(found: _PixabayPhoto) -> Photo | None:
    size = _shrunk((found["imageWidth"], found["imageHeight"]), _PIXABAY_LONGEST)
    author, page = found["user"], found["pageURL"]
    credit = credit_for(PhotoTerms(author, "", _PIXABAY_NAME, page, _PIXABAY_NAME))
    if credit is None or not is_large_enough(size):
        return None
    file = PhotoFile(found["largeImageURL"], CREATOR_ASSET_MIME_JPEG, size)
    return Photo(str(found["id"]), credit, b"", file, found["tags"])


class PixabayPhotos:
    """A ``PhotoLibrary`` over the API of Pixabay.

    A usual key gets files of 1280 points, so only upright photos are sharp enough.
    """

    def __init__(self, key: SecretStr) -> None:
        self._web = PhotoWeb(_PIXABAY_NAME, _PIXABAY_HOSTS)
        self._key = key

    async def _ask(self, asked: dict[str, str]) -> _PixabayPage:
        params = {
            "key": self._key.get_secret_value(),
            "image_type": "photo",
            "safesearch": "true",
            **asked,
        }
        request = httpx.Request("GET", PIXABAY, params=params)
        return await self._web.ask(request, _PIXABAY_PAGE) or _PixabayPage(
            totalHits=0, hits=[]
        )

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        """The upright photos found for ``words``; ``offset`` counts pages."""
        found = await self._ask({
            "q": words.own[:_LONGEST_WORDS],
            "lang": "pt" if words.is_portuguese else "en",
            "orientation": "vertical",
            "per_page": str(_PIXABAY_PER_PAGE),
            "page": str(offset + 1),
        })
        photos = [
            (photo, each["webformatURL"])
            for each in found["hits"]
            if (photo := _from_pixabay(each))
        ]
        seen = await self._web.with_small(photos)
        last = min(found["totalHits"], _PIXABAY_LAST)
        more = (offset + 1) * _PIXABAY_PER_PAGE < last
        return FoundPhotos(seen, offset + 1 if more else None)

    async def photo(self, title: str, width: int) -> Photo | None:
        """One photo in its only size; None when it may not be used."""
        del width
        if not title.isdecimal():
            return None
        found = await self._ask({"id": title})
        return _from_pixabay(found["hits"][0]) if found["hits"] else None

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        return await self._web.content(photo)


__all__ = ["PEXELS", "PIXABAY", "PexelsPhotos", "PixabayPhotos"]
