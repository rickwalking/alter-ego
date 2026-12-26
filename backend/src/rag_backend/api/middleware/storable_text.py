"""Refuse text that the database cannot store.

PostgreSQL stores no null character, and half of a surrogate pair (one part of an emoji)
has no UTF-8 form. Either one used to fail deep inside a request as a 500.
"""

from __future__ import annotations

import json
import re
from urllib.parse import unquote_to_bytes

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from rag_backend.api.middleware.coded_error_handler import CODE_FIELD, DETAIL_FIELD

ERR_TEXT_NOT_STORABLE = "text_not_storable"

_HTTP = "http"
_BODY = "http.request"
_JSON_TYPE = b"json"
_CONTENT_TYPE = b"content-type"
_NULL = "\x00"
_NULL_BYTE = b"\x00"
_SUSPECT = re.compile(rb"\\u(?:0000|d[89a-f])", re.IGNORECASE)
_UNPROCESSABLE = 422
_CLEANS_ITS_TEXT = "/api/autopilot/"
"""The bots' API takes control characters out of its text itself."""


def _is_storable(text: str) -> bool:
    try:
        text.encode()
    except UnicodeEncodeError:
        return False
    return _NULL not in text


def is_storable_json(body: bytes) -> bool:
    """Whether every text in ``body`` can be stored; a malformed body is not judged."""
    if _SUSPECT.search(body) is None:
        return True
    try:
        waiting: list[object] = [json.loads(body)]
    except (ValueError, RecursionError):
        return True
    while waiting:
        value = waiting.pop()
        if isinstance(value, str) and not _is_storable(value):
            return False
        if isinstance(value, dict):
            waiting.extend([*value.keys(), *value.values()])
        elif isinstance(value, list):
            waiting.extend(value)
    return True


def _sends_json(scope: Scope) -> bool:
    """Whether the request has a JSON body that no route cleans."""
    return not scope["path"].startswith(_CLEANS_ITS_TEXT) and any(
        name == _CONTENT_TYPE and _JSON_TYPE in value.lower()
        for name, value in scope["headers"]
    )


def _names_null(scope: Scope) -> bool:
    query: bytes = scope.get("query_string", b"")
    return _NULL in scope["path"] or _NULL_BYTE in unquote_to_bytes(query)


async def _read(receive: Receive) -> tuple[bytes, Message]:
    """The whole request body, and the one message that hands it on."""
    parts: list[bytes] = []
    while True:
        message = await receive()
        if message["type"] != _BODY:
            return b"", message
        parts.append(message.get("body", b""))
        if not message.get("more_body", False):
            body = b"".join(parts)
            return body, {"type": _BODY, "body": body, "more_body": False}


def _replay(first: Message, receive: Receive) -> Receive:
    """Hand out ``first``, then go on with ``receive``."""
    waiting = [first]

    async def _next() -> Message:
        return waiting.pop() if waiting else await receive()

    return _next


class StorableTextMiddleware:
    """Answers 422 for a path, query or JSON body with text nobody can store."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Check the request; its body reaches the app unchanged."""
        if scope["type"] != _HTTP:
            await self._app(scope, receive, send)
            return
        refused = _names_null(scope)
        if not refused and _sends_json(scope):
            body, whole = await _read(receive)
            refused = not is_storable_json(body)
            receive = _replay(whole, receive)
        if refused:
            answer = JSONResponse(
                {
                    DETAIL_FIELD: ERR_TEXT_NOT_STORABLE,
                    CODE_FIELD: ERR_TEXT_NOT_STORABLE,
                },
                status_code=_UNPROCESSABLE,
            )
            await answer(scope, receive, send)
            return
        await self._app(scope, receive, send)


__all__ = ["ERR_TEXT_NOT_STORABLE", "StorableTextMiddleware", "is_storable_json"]
