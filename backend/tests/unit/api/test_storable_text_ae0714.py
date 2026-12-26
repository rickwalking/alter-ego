"""Text the database cannot store is refused before a route runs.

Gherkin: tests/features/server_answers_ae0714.feature
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route
from starlette.types import Receive

from rag_backend.api.middleware.storable_text import (
    ERR_TEXT_NOT_STORABLE,
    StorableTextMiddleware,
    is_storable_json,
)

_JSON = {"Content-Type": "application/json; charset=utf-8"}
_HALF = b'{"a": ["ok", {"b": "\\ud83d"}]}'
_NULL = b'{"a": "x\\u0000y"}'


async def _echo(request: Request) -> Response:
    return Response(await request.body(), headers={"x-reached": "yes"})


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    route = Route("/{rest:path}", _echo, methods=["GET", "POST"])
    app = StorableTextMiddleware(Starlette(routes=[route]))
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as made:
        yield made


# Scenario: Text that cannot be stored is refused
@pytest.mark.parametrize(
    "body",
    [
        _HALF,
        _NULL,
        b'{"\\uDE00": 1}',
        b'"\\ude00\\ud83d"',
        b'["\\ud83d \\ude00"]',
    ],
)
async def test_a_body_is_refused(client: AsyncClient, body: bytes) -> None:
    answer = await client.post("/x", content=body, headers=_JSON)
    assert answer.status_code == 422
    assert answer.json() == {
        "detail": ERR_TEXT_NOT_STORABLE,
        "code": ERR_TEXT_NOT_STORABLE,
    }
    assert "x-reached" not in answer.headers


# Scenario: Text that cannot be stored is refused
@pytest.mark.parametrize("url", ["/x?status=%00", "/x?a=b&%00=1", "/a%00b"])
async def test_a_null_in_the_address_is_refused(client: AsyncClient, url: str) -> None:
    assert (await client.get(url)).status_code == 422


# Scenario: Text that cannot be stored is refused
async def test_a_body_in_parts_is_read_whole(client: AsyncClient) -> None:
    async def parts() -> AsyncIterator[bytes]:
        yield _HALF[:22]
        yield _HALF[22:]

    answer = await client.post("/x", content=parts(), headers=_JSON)
    assert answer.status_code == 422


# Scenario: Whole emoji and odd but storable text pass unchanged
@pytest.mark.parametrize(
    "body",
    [
        json.dumps({"a": "\U0001f600 \u00e9"}).encode(),
        json.dumps({"a": "\\ud83d and \\u0000 as words"}).encode(),
        b"",
        b'{"broken": "\\ud83d',
        b"[" * 100_000 + b'"\\ud83d"',
    ],
)
async def test_other_bodies_pass_unchanged(client: AsyncClient, body: bytes) -> None:
    answer = await client.post("/x?q=%20%2500", content=body, headers=_JSON)
    assert (answer.status_code, answer.content) == (200, body)


# Scenario: The bots' API cleans its own text
async def test_the_autopilot_api_gets_the_text_as_sent(client: AsyncClient) -> None:
    answer = await client.post("/api/autopilot/topics", content=_NULL, headers=_JSON)
    assert (answer.status_code, answer.content) == (200, _NULL)


# Scenario: Whole emoji and odd but storable text pass unchanged
async def test_a_file_is_not_read_as_text(client: AsyncClient) -> None:
    answer = await client.post(
        "/x", content=_NULL, headers={"Content-Type": "application/octet-stream"}
    )
    assert (answer.status_code, answer.content) == (200, _NULL)


def test_a_plain_body_is_not_parsed(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(_body: bytes) -> object:
        raise AssertionError

    monkeypatch.setattr(json, "loads", refuse)
    assert is_storable_json(b'{"a": "caf\\u00e9"}')


# Scenario: Whole emoji and odd but storable text pass unchanged
async def test_a_caller_who_leaves_is_told_to_the_app() -> None:
    left = [
        {"type": "http.request", "body": b"{", "more_body": True},
        {"type": "http.disconnect"},
    ]
    seen: list[object] = []

    async def receive() -> dict[str, object]:
        return left.pop(0)

    async def send(_message: object) -> None:
        raise AssertionError

    async def app(_scope: object, receive: Receive, _send: object) -> None:
        seen.append(await receive())

    scope = {
        "type": "http",
        "path": "/x",
        "headers": [(b"content-type", b"application/json")],
    }
    await StorableTextMiddleware(app)(scope, receive, send)
    assert seen == [{"type": "http.disconnect"}]
