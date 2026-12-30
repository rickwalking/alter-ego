"""The photos Openverse knows from other libraries.

Without credentials it takes about ten searches a day, all people together. Its photos
of Flickr and rawpixel come 1024 or 1300 points long, so only upright ones are sharp
enough on a slide.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Annotated, NotRequired
from uuid import UUID

import httpx
from pydantic import Field, OnErrorOmit, SecretStr, TypeAdapter
from typing_extensions import TypedDict

from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_MIME_JPEG
from rag_backend.modules.slide_editor.application.photos import FoundPhotos
from rag_backend.modules.slide_editor.domain.photo import (
    Photo,
    PhotoFile,
    PhotoTerms,
    credit_for,
)
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords
from rag_backend.modules.slide_editor.infrastructure.photo_web import PhotoWeb

OPENVERSE = "https://api.openverse.org/v1"
_IMAGES = f"{OPENVERSE}/images/"
_NAME = "openverse"
_NOT_LET_IN = "not let in"
_HOSTS = frozenset({
    "api.openverse.org",
    "live.staticflickr.com",
    "images.rawpixel.com",
    "cdn.stocksnap.io",
})
_LIBRARIES = {"flickr": "Flickr", "rawpixel": "rawpixel", "stocksnap": "StockSnap"}
"""Those that Wikimedia Commons does not have as a whole."""
_LICENCES = {"by": "CC BY {}", "cc0": "CC0", "pdm": "Public domain"}
_LONG_SIDE = re.compile(r"/(?:image|editor)_(\d+)/")
"""rawpixel says in the address how long the side is that it gives away."""
_LEAST = (680, 900)
_PER_PAGE = 20
_EARLY = 60.0


class _Tag(TypedDict):
    name: str


class _Image(TypedDict):
    id: UUID
    title: NotRequired[str | None]
    url: str
    foreign_landing_url: str
    creator: NotRequired[str | None]
    license: str
    license_version: NotRequired[str | None]
    source: str
    width: int | None
    height: int | None
    mature: bool
    unstable__sensitivity: NotRequired[list[str]]
    tags: NotRequired[list[_Tag] | None]


class _Found(TypedDict):
    page: int
    page_count: int
    results: list[OnErrorOmit[_Image]]


class _Token(TypedDict):
    access_token: str
    expires_in: Annotated[float, Field(gt=0)]


_FOUND, _IMAGE = TypeAdapter(_Found), TypeAdapter(_Image)
_TOKEN = TypeAdapter(_Token)


@dataclass
class OpenversePass:
    """The credentials of this installation and the token they were changed for."""

    client_id: str
    secret: SecretStr
    _token: str = field(default="", repr=False)
    _until: float = 0.0

    async def headers(self, web: PhotoWeb) -> dict[str, str]:
        """What to say with a question: nothing without credentials."""
        if not self.client_id or not self.secret.get_secret_value():
            return {}
        if time.monotonic() >= self._until:
            await self._renew(web)
        return {"Authorization": f"Bearer {self._token}"}

    async def _renew(self, web: PhotoWeb) -> None:
        form = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.secret.get_secret_value(),
        }
        asked = httpx.Request("POST", f"{OPENVERSE}/auth_tokens/token/", data=form)
        given = await web.ask(asked, _TOKEN)
        if given is None:
            raise web.unreachable(_NOT_LET_IN)
        self._token = given["access_token"]
        self._until = time.monotonic() + given["expires_in"] - _EARLY


def _size(image: _Image) -> tuple[int, int]:
    """The size of the file that comes, which may be smaller than the original."""
    width, height = image["width"] or 0, image["height"] or 0
    said = _LONG_SIDE.search(image["url"])
    longest = max(width, height)
    if said is None or longest <= int(said[1]):
        return width, height
    part = int(said[1]) / longest
    return int(width * part), int(height * part)


def _photo(image: _Image) -> Photo | None:
    """The photo, when it may be used and is one a slide can show."""
    size, library = _size(image), _LIBRARIES.get(image["source"])
    sharp = all(own >= least for own, least in zip(size, _LEAST, strict=True))
    unsafe = image["mature"] or image.get("unstable__sensitivity")
    if library is None or not sharp or unsafe:
        return None
    licence = _LICENCES.get(image["license"], "")
    credit = credit_for(
        PhotoTerms(
            author=image.get("creator") or "",
            wanted_credit="",
            licence=licence.format(image.get("license_version") or ""),
            page=image["foreign_landing_url"],
            library=library,
        )
    )
    if credit is None:
        return None
    title = image.get("title") or library
    tags = " ".join(each["name"] for each in image.get("tags") or [])
    file = PhotoFile(image["url"], CREATOR_ASSET_MIME_JPEG, size)
    return Photo(str(image["id"]), credit, b"", file, f"{title}\n{tags}")


class OpenversePhotos:
    """A ``PhotoLibrary`` over the public API of Openverse."""

    def __init__(self, known: OpenversePass) -> None:
        self._web, self._pass = PhotoWeb(_NAME, _HOSTS), known

    async def search(self, words: PhotoWords, offset: int) -> FoundPhotos:
        """The upright photos found for ``words``; ``offset`` counts pages."""
        asked = httpx.Request(
            "GET",
            _IMAGES,
            params={
                "q": words.abroad,
                "license": ",".join(_LICENCES),
                "source": ",".join(_LIBRARIES),
                "aspect_ratio": "tall",
                "mature": "false",
                "page_size": str(_PER_PAGE),
                "page": str(offset + 1),
            },
            headers=await self._pass.headers(self._web),
        )
        found = await self._web.ask(asked, _FOUND)
        if found is None:
            return FoundPhotos((), None)
        photos = [
            (photo, f"{_IMAGES}{photo.title}/thumb/")
            for image in found["results"]
            if (photo := _photo(image))
        ]
        more = found["page"] < found["page_count"]
        seen = await self._web.with_small(photos)
        return FoundPhotos(seen, offset + 1 if more else None)

    async def photo(self, title: str, width: int) -> Photo | None:
        """One photo in its only size; None when it may not be used."""
        del width
        try:
            name = UUID(title)
        except ValueError:
            return None
        headers = await self._pass.headers(self._web)
        asked = httpx.Request("GET", f"{_IMAGES}{name}/", headers=headers)
        image = await self._web.ask(asked, _IMAGE)
        return _photo(image) if image else None

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        return await self._web.content(photo)


__all__ = ["OPENVERSE", "OpenversePass", "OpenversePhotos"]
