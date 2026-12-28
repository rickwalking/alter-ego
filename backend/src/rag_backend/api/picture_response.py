"""The one answer for a picture file: how long it is kept, 304, and its small copies.

A route checks who asks and finds the file; this answers. The checks run on every
request, so a 304 is sent only to somebody who may see the picture.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fastapi import status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.datastructures import Headers, QueryParams
from starlette.types import Receive, Scope, Send

from rag_backend.application.services.pictures.small import small_picture
from rag_backend.application.services.pictures.version import version_of
from rag_backend.domain.constants.cdn import HEADER_CACHE_CONTROL
from rag_backend.domain.constants.pictures import (
    CACHE_PRIVATE_ASKED,
    CACHE_PRIVATE_KEPT,
    CACHE_PUBLIC_ASKED,
    CACHE_PUBLIC_KEPT,
    ERR_PICTURE_WIDTH,
    PICTURE_VERSION_QUERY,
    PICTURE_WIDTH_QUERY,
    SMALL_PICTURE_MEDIA_TYPE,
    SMALL_PICTURE_WIDTHS,
)

_HEADER_ETAG = "etag"
_HEADER_CONTENT_TYPE = "content-type"
_HEADER_IF_NONE_MATCH = "if-none-match"
_ANY_ETAG = "*"
_WEAK_ETAG = "W/"
_CACHE_NO_STORE = "no-store"
_WIDTHS = {str(width): width for width in SMALL_PICTURE_WIDTHS}

_POLICIES: dict[tuple[bool, bool], str] = {
    (True, True): CACHE_PUBLIC_KEPT,
    (True, False): CACHE_PUBLIC_ASKED,
    (False, True): CACHE_PRIVATE_KEPT,
    (False, False): CACHE_PRIVATE_ASKED,
}


@dataclass(frozen=True, kw_only=True)
class Picture:
    """A picture file the caller of a route may see.

    ``public`` when anybody may. ``never_changes`` when the address names the content
    itself, so it needs no version. The small copies are kept in ``kept_in``, by
    default the folder of the file.
    """

    file: Path
    media_type: str | None = None
    public: bool = False
    never_changes: bool = False
    kept_in: Path | None = None


class PictureResponse(FileResponse):
    """Sends a picture, or says that the browser has it.

    Only the version the file has now (``?v=``) is kept without asking again. Any other
    gets the present picture and has to be asked for each time, so an address with an
    old or invented version never holds on to a picture. ``?w=`` asks for a small copy.
    """

    def __init__(self, picture: Picture) -> None:
        self.picture = picture
        super().__init__(
            str(picture.file),
            media_type=picture.media_type,
            headers={HEADER_CACHE_CONTROL: self._policy(kept=picture.never_changes)},
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Answer the request in ``scope``."""
        query = QueryParams(scope.get("query_string", b""))
        width = query.get(PICTURE_WIDTH_QUERY)
        if width is not None and width not in _WIDTHS:
            await _refused()(scope, receive, send)
            return
        await run_in_threadpool(self._prepare, query)
        if self._is_known(Headers(scope=scope)):
            await self._not_modified()(scope, receive, send)
            return
        await super().__call__(scope, receive, send)

    def _prepare(self, query: QueryParams) -> None:
        """Choose the file to send and name what is sent."""
        stat = self.picture.file.stat()
        version = version_of(stat)
        kept = self.picture.never_changes or query.get(PICTURE_VERSION_QUERY) == version
        width = query.get(PICTURE_WIDTH_QUERY)
        if width is not None:
            small = self._small(width)
            if small is None:
                kept = False
            else:
                self.path = str(small)
                self.headers[_HEADER_CONTENT_TYPE] = SMALL_PICTURE_MEDIA_TYPE
                stat = small.stat()
                version = f"{version}-{width}"
        self.headers[HEADER_CACHE_CONTROL] = self._policy(kept=kept)
        self.headers[_HEADER_ETAG] = f'"{version}"'
        self.stat_result = stat
        self.set_stat_headers(stat)

    def _small(self, width: str) -> Path | None:
        file = self.picture.file
        return small_picture(file, self.picture.kept_in or file.parent, _WIDTHS[width])

    def _policy(self, *, kept: bool) -> str:
        return _POLICIES[self.picture.public, kept]

    def _is_known(self, headers: Headers) -> bool:
        """Whether the browser named the picture that would be sent."""
        named = headers.get(_HEADER_IF_NONE_MATCH)
        if named is None:
            return False
        tags = [each.strip().removeprefix(_WEAK_ETAG) for each in named.split(",")]
        return _ANY_ETAG in tags or self.headers[_HEADER_ETAG] in tags

    def _not_modified(self) -> Response:
        kept = (HEADER_CACHE_CONTROL, _HEADER_ETAG)
        return Response(
            status_code=status.HTTP_304_NOT_MODIFIED,
            headers={name: self.headers[name] for name in kept},
        )


def _refused() -> Response:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": ERR_PICTURE_WIDTH},
        headers={HEADER_CACHE_CONTROL: _CACHE_NO_STORE},
    )


__all__ = ["Picture", "PictureResponse"]
