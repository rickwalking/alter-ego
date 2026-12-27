"""A LinkedIn that answers from memory."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

import httpx

DOCUMENT = "urn:li:document:D1"
POST = "urn:li:share:77"
TOKEN = "the-secret-token"
UPLOAD = "https://www.linkedin.com/dms-uploads/1"
SCOPES = "openid,profile,w_member_social"

Answer = Callable[[httpx.Request], httpx.Response]


def _posted(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(201, headers={"x-restli-id": POST})


@dataclass
class FakeLinkedIn:
    """Each answer can be exchanged. ``posts`` holds what it was told to post."""

    scope: str = SCOPES
    expires_in: int = 60 * 24 * 3600
    member: str = "m1"
    upload_at: str = UPLOAD
    statuses: list[str] = field(default_factory=lambda: ["AVAILABLE"])
    on_post: Answer = _posted
    on_start: Answer | None = None
    requests: list[httpx.Request] = field(default_factory=list)
    posts: list[dict[str, object]] = field(default_factory=list)
    files: list[bytes] = field(default_factory=list)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path == "/oauth/v2/accessToken":
            return httpx.Response(200, json=self._grant())
        if path == "/v2/userinfo":
            return httpx.Response(200, json={"sub": self.member, "name": "Ana Souza"})
        if path == "/rest/posts":
            self.posts.append(json.loads(request.content))
            return self.on_post(request)
        if request.method == "PUT":
            self.files.append(request.content)
            return httpx.Response(201)
        if request.method == "POST":
            return self._start(request)
        status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return httpx.Response(200, json={"status": status})

    @asynccontextmanager
    async def client(self) -> AsyncIterator[httpx.AsyncClient]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(self)) as client:
            yield client

    def _start(self, request: httpx.Request) -> httpx.Response:
        if self.on_start is not None:
            return self.on_start(request)
        place = {"uploadUrl": self.upload_at, "document": DOCUMENT}
        return httpx.Response(200, json={"value": place})

    def _grant(self) -> dict[str, object]:
        return {
            "access_token": TOKEN,
            "expires_in": self.expires_in,
            "scope": self.scope,
        }


def refusing(status: int) -> Answer:
    """LinkedIn says no."""
    return lambda _request: httpx.Response(status, json={"code": "NO"})


def losing(error: type[httpx.TransportError]) -> Answer:
    """The line breaks."""

    def lose(request: httpx.Request) -> httpx.Response:
        raise error("lost", request=request)

    return lose
