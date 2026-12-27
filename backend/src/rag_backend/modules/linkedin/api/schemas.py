"""Request and response bodies of publishing on LinkedIn."""

from __future__ import annotations

from datetime import datetime
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from rag_backend.modules.linkedin.constants import (
    TEXT_MAX_CHARS,
    PostLanguage,
    PostState,
    Problem,
)
from rag_backend.modules.linkedin.domain.models import Connection, Post

_CODE_MAX = 2000
_STATE_MAX = 200
_SHOWN_MAX = 2 * TEXT_MAX_CHARS
_POST_PAGE = "https://www.linkedin.com/feed/update/{urn}/"


class ConnectStart(BaseModel):
    """Where the person goes to agree."""

    address: str


class ConnectReturn(BaseModel):
    """What LinkedIn sent back with the person."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=_CODE_MAX)
    state: str = Field(min_length=1, max_length=_STATE_MAX)


class ConnectionView(BaseModel):
    """The connected profile, without its token."""

    name: str
    ends_at: datetime
    ended: bool
    ends_soon: bool

    @classmethod
    def of(cls, connection: Connection, now: datetime) -> Self:
        """The view of ``connection``."""
        return cls(
            name=connection.member.name,
            ends_at=connection.ends_at,
            ended=not connection.works(now),
            ends_soon=connection.ends_soon(now),
        )


class PostView(BaseModel):
    """What happened to the carousel on LinkedIn in one language."""

    state: PostState
    scheduled_at: datetime | None
    address: str | None
    problem: Problem | None

    @classmethod
    def of(cls, post: Post) -> Self:
        """The view of ``post``."""
        return cls(
            state=post.state,
            scheduled_at=post.scheduled_at,
            address=_POST_PAGE.format(urn=post.urn) if post.urn else None,
            problem=post.problem,
        )


class LinkedInView(BaseModel):
    """All the page shows. ``offered`` is false where LinkedIn is not set up."""

    offered: bool
    connection: ConnectionView | None = None
    post: PostView


class PublishBody(BaseModel):
    """Post it now, or at ``at``.

    ``text`` is the text the page shows, so an unsaved change is never lost.
    ``looked`` says that the person looked on LinkedIn after an answer got lost.
    """

    model_config = ConfigDict(extra="forbid")

    language: PostLanguage
    text: str = Field(max_length=_SHOWN_MAX)
    at: AwareDatetime | None = None
    looked: bool = False


__all__ = [
    "ConnectReturn",
    "ConnectStart",
    "ConnectionView",
    "LinkedInView",
    "PostView",
    "PublishBody",
]
