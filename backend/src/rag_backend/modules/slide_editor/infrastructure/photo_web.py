"""How this server asks a library of photos: https, its own hosts, no redirects.

A library learns the words that were searched and the name of this program. It never
meets the person who searches: the small photos also come through here.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from http import HTTPStatus
from typing import TypeVar
from urllib.parse import urlsplit

import httpx
import structlog
from pydantic import TypeAdapter, ValidationError

from rag_backend.domain.constants.creator_asset import CREATOR_ASSET_MAX_BYTES
from rag_backend.modules.slide_editor.constants import (
    CODE_PHOTOS_UNREACHABLE,
    CODE_PHOTOS_USED_UP,
)
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError
from rag_backend.modules.slide_editor.domain.photo import Photo

logger = structlog.get_logger(__name__)

AGENT = "CarouselStudioBot/1.0"
_SMALL_MAX_BYTES = 400_000
_SMALL_AT_ONCE = 6
_SMALL_SECONDS = 4.0
_CONNECT_SECONDS = 5.0
_LOG_FAILED = "photo_library_failed"
_LOG_USED_UP = "photo_library_used_up"

AnswerT = TypeVar("AnswerT")


@dataclass(frozen=True)
class PhotoWeb:
    """What may be asked: the addresses of the files are only taken from ``hosts``."""

    name: str
    hosts: frozenset[str]
    headers: Mapping[str, str] = field(default_factory=dict, repr=False)
    seconds: float = 8.0

    def client(self) -> httpx.AsyncClient:
        """A client that follows no redirect, so an answer cannot lead elsewhere."""
        return httpx.AsyncClient(
            headers={"User-Agent": AGENT, **self.headers},
            timeout=httpx.Timeout(
                self.seconds, connect=min(self.seconds, _CONNECT_SECONDS)
            ),
            trust_env=False,
        )

    async def ask(
        self, asked: httpx.Request, form: TypeAdapter[AnswerT]
    ) -> AnswerT | None:
        """The answer to one question; None for something that is not there."""
        async with self.client() as client:
            asked.headers.update({**client.headers, **asked.headers})
            try:
                response = await client.send(asked)
                if response.status_code == HTTPStatus.NOT_FOUND:
                    return None
                if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
                    logger.warning(_LOG_USED_UP, library=self.name)
                    raise EditorRefusalError(CODE_PHOTOS_USED_UP)
                response.raise_for_status()
                return form.validate_json(response.content)
            except (httpx.HTTPError, ValidationError) as exc:
                raise self.unreachable(type(exc).__name__) from exc

    def unreachable(self, why: str) -> EditorRefusalError:
        """The refusal for a library that did not answer as it should."""
        logger.warning(_LOG_FAILED, library=self.name, error=why)
        return EditorRefusalError(CODE_PHOTOS_UNREACHABLE)

    async def content(self, photo: Photo) -> bytes | None:
        """The file of ``photo``; None when it is larger than we take."""
        async with self.client() as client:
            try:
                return await self.read(
                    client, photo.file.address, CREATOR_ASSET_MAX_BYTES
                )
            except httpx.HTTPError as exc:
                raise self.unreachable(type(exc).__name__) from exc

    async def with_small(self, found: Sequence[tuple[Photo, str]]) -> tuple[Photo, ...]:
        """The photos whose small file, at the address beside each, came."""
        turn = asyncio.Semaphore(_SMALL_AT_ONCE)

        async def _seen(client: httpx.AsyncClient, each: tuple[Photo, str]) -> bytes:
            async with turn:
                try:
                    async with asyncio.timeout(_SMALL_SECONDS):
                        read = await self.read(client, each[1], _SMALL_MAX_BYTES)
                except (httpx.HTTPError, TimeoutError):
                    return b""
            return read or b""

        async with self.client() as client:
            small = await asyncio.gather(*(_seen(client, each) for each in found))
        pairs = zip(found, small, strict=True)
        return tuple(replace(each[0], small=got) for each, got in pairs if got)

    async def read(
        self, client: httpx.AsyncClient, address: str, most: int
    ) -> bytes | None:
        """A file of this library, from nowhere else; None when larger than ``most``."""
        if not self.is_theirs(address):
            return None
        async with client.stream("GET", address) as response:
            response.raise_for_status()
            content = bytearray()
            async for part in response.aiter_bytes():
                content += part
                if len(content) > most:
                    return None
        return bytes(content)

    def is_theirs(self, address: str) -> bool:
        """Whether a file is at one of the hosts of this library, over https."""
        parts = urlsplit(address)
        return parts.scheme == "https" and parts.netloc in self.hosts


__all__ = ["AGENT", "PhotoWeb"]
