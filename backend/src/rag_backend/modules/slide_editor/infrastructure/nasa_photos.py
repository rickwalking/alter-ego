"""The photos of NASA: space, the Earth, flight and technology, in English.

NASA's own photos are free of copyright and ask for its name. The library also shows
work of partners, which is left out, and so are its emblems, which are protected.
"""

from __future__ import annotations

import re
from typing import NotRequired
from urllib.parse import quote

import httpx
from pydantic import OnErrorOmit, TypeAdapter
from typing_extensions import TypedDict

from rag_backend.domain.constants.creator_asset import (
    CREATOR_ASSET_MAX_BYTES,
    CREATOR_ASSET_MAX_DIMENSION,
    CREATOR_ASSET_MAX_PIXELS,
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

NASA_SEARCH = "https://images-api.nasa.gov/search"
_PAGE = "https://images.nasa.gov/details/"
_NAME, _NASA = "nasa", "NASA"
_HOSTS = frozenset({"images-assets.nasa.gov"})
_ID = re.compile(r"[\w .()+-]{1,120}")
_THEIRS = re.compile(r"NASA(?:/[\w.' -]+)*")
"""A maker that is NASA alone, or its own center and photographer."""
_OF_OTHERS = re.compile(
    r"©|\(c\)|copyright|courtesy|all rights reserved"
    r"|(?:credit|photo by|image by)\W+(?!\W*NASA)",
    re.IGNORECASE,
)
_EMBLEM = re.compile(r"\b(?:logo|insignia|emblem|patch|meatball)s?\b", re.IGNORECASE)
_PARTNERS = re.compile(
    r"\b(?:ESA|JAXA|CSA|Roscosmos|SpaceX|Boeing|Caltech|University|Institute|ISRO)\b"
)
_PER_PAGE = 24


class _Said(TypedDict):
    nasa_id: str
    title: str
    center: NotRequired[str]
    description: NotRequired[str]
    keywords: NotRequired[list[str]]
    photographer: NotRequired[str]
    secondary_creator: NotRequired[str]


class _Link(TypedDict):
    href: str
    rel: NotRequired[str]
    width: NotRequired[int]
    height: NotRequired[int]
    size: NotRequired[int]


class _Item(TypedDict):
    data: list[_Said]
    links: NotRequired[list[_Link]]


class _More(TypedDict):
    rel: str


class _Collection(TypedDict):
    items: list[OnErrorOmit[_Item]]
    links: NotRequired[list[_More]]


class _Answer(TypedDict):
    collection: _Collection


_ANSWER = TypeAdapter(_Answer)


def _is_theirs(said: _Said) -> bool:
    """Whether nobody but NASA is said to have made the photo."""
    makers = (said.get("photographer"), said.get("secondary_creator"))
    if any(
        _THEIRS.fullmatch(each) is None or _PARTNERS.search(each)
        for each in makers
        if each
    ):
        return False
    words = " ".join((said["title"], *said.get("keywords", [])))
    return not (_OF_OTHERS.search(said.get("description", "")) or _EMBLEM.search(words))


def _best(links: list[_Link]) -> _Link | None:
    """The largest file that we take."""
    fit = [
        link
        for link in links
        if link["href"].lower().endswith((".jpg", ".jpeg"))
        and link.get("size", 0) <= CREATOR_ASSET_MAX_BYTES
        and is_large_enough(_size(link))
        and max(_size(link)) <= CREATOR_ASSET_MAX_DIMENSION
        and link.get("width", 0) * link.get("height", 0) <= CREATOR_ASSET_MAX_PIXELS
    ]
    return max(fit, key=lambda link: link.get("width", 0), default=None)


def _size(link: _Link) -> tuple[int, int]:
    return link.get("width", 0), link.get("height", 0)


def _photo(item: _Item) -> tuple[Photo, str] | None:
    """The photo and the address of its small file, when it may be used."""
    said, links = item["data"][0], item.get("links", [])
    best = _best(links)
    small = next((each["href"] for each in links if each.get("rel") == "preview"), None)
    if best is None or small is None or not _is_theirs(said):
        return None
    author = said.get("photographer") or said.get("secondary_creator")
    if not author or len(author) > AUTHOR_MAX_CHARS:
        author = f"{_NASA}/{said['center']}" if said.get("center") else _NASA
    page = f"{_PAGE}{quote(said['nasa_id'])}"
    credit = credit_for(PhotoTerms(author, "", "Public domain", page, _NASA))
    if credit is None:
        return None
    about = "\n".join((said["title"], *said.get("keywords", [])))
    file = PhotoFile(best["href"], CREATOR_ASSET_MIME_JPEG, _size(best))
    return Photo(said["nasa_id"], credit, b"", file, about), small


class NasaPhotos:
    """A ``PhotoLibrary`` over the public API of NASA's images."""

    def __init__(self) -> None:
        self._web = PhotoWeb(_NAME, _HOSTS)

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        """The photos about ``words``; ``offset`` counts pages."""
        answer = await self._ask({
            "q": words.in_english,
            "media_type": "image",
            "page_size": str(_PER_PAGE),
            "page": str(offset + 1),
        })
        photos = [
            found
            for item in answer["items"]
            if (found := _photo(item)) and words.are_in(found[0].name)
        ]
        more = any(each["rel"] == "next" for each in answer.get("links", []))
        seen = await self._web.with_small(photos)
        return FoundPhotos(seen, offset + 1 if more else None)

    async def photo(self, title: str, width: int) -> Photo | None:
        """One photo, as large as we take it; None when it may not be used."""
        del width
        if _ID.fullmatch(title) is None:
            return None
        answer = await self._ask({"nasa_id": title, "media_type": "image"})
        found = _photo(answer["items"][0]) if answer["items"] else None
        return found[0] if found and found[0].title == title else None

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        return await self._web.content(photo)

    async def _ask(self, asked: dict[str, str]) -> _Collection:
        request = httpx.Request("GET", NASA_SEARCH, params=asked)
        answer = await self._web.ask(request, _ANSWER)
        return answer["collection"] if answer else _Collection(items=[])


__all__ = ["NASA_SEARCH", "NasaPhotos"]
