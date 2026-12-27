"""What the LinkedIn module needs from outside."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from rag_backend.modules.linkedin.constants import Problem
from rag_backend.modules.linkedin.domain.models import (
    Ask,
    Claimed,
    Connection,
    Grant,
    Material,
    Member,
    Post,
    PostKey,
    Visitor,
)


class SignIn(Protocol):
    """LinkedIn's sign-in."""

    def address(self, state: str) -> str:
        """Where a person agrees to the connection."""
        ...

    async def grant(self, code: str) -> Grant:
        """Trade the code of a person who agreed."""
        ...

    async def member(self, grant: Grant) -> Member:
        """Whose profile it is."""
        ...


class Channel(Protocol):
    """LinkedIn's documents and posts."""

    async def upload(self, connection: Connection, material: Material) -> str:
        """Hand over the document and wait until it can be posted; its address."""
        ...

    async def post(
        self, connection: Connection, material: Material, document: str
    ) -> str:
        """Post it; the address of the post, or ``AnswerLostError``."""
        ...


class Connections(Protocol):
    """The kept connections, one for each company."""

    async def read(self, company_key: str) -> Connection | None:
        """The connection of this company alone."""
        ...

    async def keep(self, connection: Connection, user_id: str) -> None:
        """Keep it in place of the one before."""
        ...

    async def forget(self, company_key: str) -> None:
        """Remove it with its token."""
        ...

    async def ended(self, connection: Connection) -> None:
        """LinkedIn no longer takes this token."""
        ...


class Visits(Protocol):
    """The people on their way to LinkedIn and back."""

    async def start(self, visitor: Visitor) -> str:
        """A secret that comes back with this person."""
        ...

    async def finish(self, state: str, visitor: Visitor) -> bool:
        """Whether it is theirs and still counts. It works once."""
        ...


class Posts(Protocol):
    """The posts asked for. Each change is kept at once by the caller's commit."""

    async def read(self, key: PostKey) -> Post:
        """What happened so far."""
        ...

    async def ask(self, ask: Ask, at: datetime) -> bool:
        """Set it for ``at``; False while another state forbids it."""
        ...

    async def cancel(self, key: PostKey) -> bool:
        """Drop a post that did not start yet."""
        ...

    async def due(self) -> Sequence[PostKey]:
        """The posts whose time has come."""
        ...

    async def claim(self, key: PostKey) -> Claimed | None:
        """Take a due post, or None when someone else did."""
        ...

    async def posting(self, claimed: Claimed) -> bool:
        """From here on LinkedIn may have posted; False when the claim was lost."""
        ...

    async def published(self, claimed: Claimed, urn: str) -> None:
        """It is on LinkedIn."""
        ...

    async def failed(self, claimed: Claimed, problem: Problem) -> None:
        """Nothing was posted."""
        ...

    async def lost(self, claimed: Claimed) -> None:
        """Nobody knows whether it was posted."""
        ...

    async def close_stale(self) -> Sequence[Claimed]:
        """Close the posts whose sender went away."""
        ...

    async def commit(self) -> None:
        """Keep what changed, and hold nothing while LinkedIn works."""
        ...


class Materials(Protocol):
    """The carousels."""

    async def check(self, key: PostKey, shown: str | None) -> None:
        """Refuse what may not be posted now, or a text other than the shown one."""
        ...

    async def load(self, key: PostKey) -> Material:
        """The saved text, the title and the document."""
        ...


class Notices(Protocol):
    """Tells the person who asked."""

    async def not_posted(self, claimed: Claimed) -> None:
        """The post needs this person again."""
        ...


class Clock(Protocol):
    """The time."""

    def now(self) -> datetime:
        """Now, in UTC."""
        ...


__all__ = [
    "Channel",
    "Clock",
    "Connections",
    "Materials",
    "Notices",
    "Posts",
    "SignIn",
    "Visits",
]
