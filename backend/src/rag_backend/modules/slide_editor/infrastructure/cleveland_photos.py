"""The open collection of the Cleveland Museum of Art: art and history, in English.

Every picture is dedicated to the public (CC0) and comes with its size, so one question
is enough for a page of them.
"""

from __future__ import annotations

import re
from typing import NotRequired

import httpx
from pydantic import OnErrorOmit, TypeAdapter
from typing_extensions import TypedDict

from rag_backend.domain.constants.creator_asset import (
    CREATOR_ASSET_MAX_BYTES,
    CREATOR_ASSET_MIME_JPEG,
)
from rag_backend.domain.models.slide_look import AUTHOR_MAX_CHARS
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

CLEVELAND = "https://openaccess-api.clevelandart.org/api/artworks/"
_NAME, _MUSEUM = "cleveland", "Cleveland Museum of Art"
_HOSTS = frozenset({"openaccess-cdn.clevelandart.org"})
_LICENCE = "CC0"
_FIELDS = "id,title,creators,images,share_license_status,url,type"
_BARE = re.compile(r"\b(?:nudes?|naked|bathers?|venus|erotic\w*)\b", re.IGNORECASE)
"""The museum has no safe setting; these titles are of bodies without clothes."""
_PER_PAGE = 24


class _File(TypedDict):
    url: str
    width: int
    height: int
    filesize: int


class _Files(TypedDict, total=False):
    web: _File | None
    print: _File | None


class _Creator(TypedDict):
    description: str | None


class _Artwork(TypedDict):
    id: int
    title: str
    share_license_status: str | None
    creators: list[_Creator]
    images: _Files | None
    url: str
    type: NotRequired[str | None]


class _Info(TypedDict):
    total: int


class _Found(TypedDict):
    info: _Info
    data: list[OnErrorOmit[_Artwork]]


class _One(TypedDict):
    data: _Artwork


_FOUND, _ONE = TypeAdapter(_Found), TypeAdapter(_One)


def _photo(work: _Artwork) -> tuple[Photo, str] | None:
    """The picture and the address of its small file, when it may be used."""
    images = work["images"] or _Files()
    web, large = images.get("web"), images.get("print")
    if web is None or large is None or _BARE.search(work["title"]):
        return None
    size = large["width"], large["height"]
    free = work["share_license_status"] == _LICENCE
    if (
        not free
        or not is_large_enough(size)
        or large["filesize"] > CREATOR_ASSET_MAX_BYTES
    ):
        return None
    makers = [
        (each["description"] or "").partition(" (")[0] for each in work["creators"]
    ]
    named = f"{makers[0]} / {_MUSEUM}" if makers and makers[0] else _MUSEUM
    author = named if len(named) <= AUTHOR_MAX_CHARS else _MUSEUM
    credit = credit_for(PhotoTerms(author, "", _LICENCE, work["url"], _MUSEUM))
    if credit is None:
        return None
    file = PhotoFile(large["url"], CREATOR_ASSET_MIME_JPEG, size)
    about = "\n".join((work["title"], *makers, work.get("type") or ""))
    return Photo(str(work["id"]), credit, b"", file, about), web["url"]


class ClevelandPhotos:
    """A ``PhotoLibrary`` over the open API of the museum."""

    def __init__(self) -> None:
        self._web = PhotoWeb(_NAME, _HOSTS)

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        """The pictures about ``words``; ``offset`` counts pictures."""
        asked = {
            "q": words.in_english,
            "cc0": "",
            "has_image": "1",
            "limit": str(_PER_PAGE),
            "skip": str(offset),
            "fields": _FIELDS,
        }
        request = httpx.Request("GET", CLEVELAND, params=asked)
        found = await self._web.ask(request, _FOUND)
        if found is None:
            return FoundPhotos((), None)
        photos = [
            photo
            for work in found["data"]
            if (photo := _photo(work)) and words.are_in(photo[0].about)
        ]
        after = offset + _PER_PAGE
        seen = await self._web.with_small(photos)
        return FoundPhotos(seen, after if after < found["info"]["total"] else None)

    async def photo(self, title: str, width: int) -> Photo | None:
        """One picture in print size; None when it may not be used."""
        del width
        if not title.isdecimal():
            return None
        request = httpx.Request("GET", f"{CLEVELAND}{title}")
        one = await self._web.ask(request, _ONE)
        found = _photo(one["data"]) if one else None
        return found[0] if found else None

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        return await self._web.content(photo)


__all__ = ["CLEVELAND", "ClevelandPhotos"]
