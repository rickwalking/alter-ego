"""Instagram for the tests: it stands where every real request would leave.

No client, whoever makes it, gets past it, so a test that asserts on ``calls`` sees
everything that would have been sent.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import parse_qsl

import httpx
import pytest

OWNER_TOKEN = "IGAAowner" + "o" * 50
OWNER_ACCOUNT = "17840000000000001"
DAY = 24 * 60 * 60


def token_of(name: str) -> str:
    """A token that looks like one of Instagram."""
    return f"IGAA{name}" + "x" * 60


@dataclass
class Account:
    """One account, with what was posted on it."""

    account_id: str
    name: str
    kind: str = "BUSINESS"
    left: int = 50
    posts: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Call:
    """One request as it arrived."""

    method: str
    path: str
    token: str
    fields: dict[str, str]


Answer = Callable[[Call], httpx.Response | None]
After = Callable[[Call], Awaitable[None]]


def graph_error(code: int, status: int = 400) -> httpx.Response:
    """A refusal as the Graph API writes it."""
    body = {"error": {"message": "no", "type": "OAuthException", "code": code}}
    return httpx.Response(status, json=body)


@dataclass
class FakeInstagram:
    """Accounts by token, containers, and what a test wants to go wrong.

    ``before`` may answer instead of it, and ``after`` runs between what it did and its
    answer; ``lose`` makes it drop the answer of a post
    that it did make, that many times.
    """

    accounts: dict[str, Account] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    containers: dict[str, str] = field(default_factory=dict)
    captions: dict[str, str] = field(default_factory=dict)
    pictures: list[str] = field(default_factory=list)
    before: Answer | None = None
    after: After | None = None
    lose: int = 0
    renewed: dict[str, str] = field(default_factory=dict)
    links: bool = True

    def account(self, token: str, account_id: str, name: str) -> Account:
        """An account that can be opened with ``token``."""
        made = Account(account_id, name)
        self.accounts[token] = made
        return made

    def writes(self) -> list[Call]:
        """The requests that would change something."""
        return [call for call in self.calls if call.method != "GET"]

    def tokens(self) -> set[str]:
        """Every token a request came with."""
        return {call.token for call in self.calls}

    async def handle(self, request: httpx.Request) -> httpx.Response:
        """Answer one request."""
        sent = dict(request.url.params) | dict(
            parse_qsl((await request.aread()).decode())
        )
        token = sent.pop("access_token", "")
        call = Call(request.method, request.url.path, token, sent)
        assert request.url.host == "graph.instagram.com", request.url.host
        self.calls.append(call)
        said = self.before(call) if self.before else None
        said = said or self._answer(call)
        if self.after:
            await self.after(call)
        return said

    def _answer(self, call: Call) -> httpx.Response:
        account = self.accounts.get(call.token)
        if account is None:
            return graph_error(190)
        what = call.path.rstrip("/").rsplit("/", 1)[-1]
        if what == "refresh_access_token":
            return self._renew(call)
        if what == "me":
            return httpx.Response(
                200,
                json={
                    "user_id": account.account_id,
                    "username": account.name,
                    "account_type": account.kind,
                },
            )
        if what in {"media", "media_publish", "content_publishing_limit"}:
            if f"/{account.account_id}/" not in call.path:
                return graph_error(10)
            return self._on_account(account, what, call)
        if call.fields.get("fields") == "permalink":
            link = {"permalink": f"https://www.instagram.com/p/{what}/"}
            return httpx.Response(200, json=link) if self.links else graph_error(1, 500)
        return httpx.Response(200, json={"status_code": self.containers[what]})

    def _on_account(self, account: Account, what: str, call: Call) -> httpx.Response:
        if what == "content_publishing_limit":
            used = {"quota_usage": 50 - account.left, "config": {"quota_total": 50}}
            return httpx.Response(200, json={"data": [used]})
        if call.method == "GET":
            return self._recent(account)
        if what == "media":
            return self._container(call)
        container = call.fields["creation_id"]
        assert self.containers[container] == "FINISHED", "posted twice"
        self.containers[container] = "PUBLISHED"
        account.posts.append(container)
        if self.lose > 0:
            self.lose -= 1
            raise httpx.ReadTimeout("the answer is lost")
        return httpx.Response(200, json={"id": f"post-{container}"})

    def _container(self, call: Call) -> httpx.Response:
        made = f"c{len(self.containers) + 1}"
        self.containers[made] = "FINISHED"
        if "image_url" in call.fields:
            self.pictures.append(call.fields["image_url"])
        else:
            self.captions[made] = call.fields["caption"]
        return httpx.Response(200, json={"id": made})

    @staticmethod
    def _recent(account: Account) -> httpx.Response:
        at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S+0000")
        data = [
            {"id": f"post-{one}", "media_type": "CAROUSEL_ALBUM", "timestamp": at}
            for one in account.posts
        ]
        return httpx.Response(200, json={"data": data})

    def _renew(self, call: Call) -> httpx.Response:
        younger = self.renewed.get(call.token, call.token)
        self.accounts[younger] = self.accounts[call.token]
        body = {
            "access_token": younger,
            "token_type": "bearer",
            "expires_in": 60 * DAY,
        }
        return httpx.Response(200, json=body)


@pytest.fixture
def instagram(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeInstagram]:
    """Every request that would leave the machine arrives here instead."""
    fake = FakeInstagram()
    fake.account(OWNER_TOKEN, OWNER_ACCOUNT, "dono")

    async def handle(_transport: object, request: httpx.Request) -> httpx.Response:
        return await fake.handle(request)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", handle)
    yield fake


__all__ = [
    "OWNER_ACCOUNT",
    "OWNER_TOKEN",
    "Account",
    "Call",
    "FakeInstagram",
    "graph_error",
    "instagram",
    "token_of",
]
