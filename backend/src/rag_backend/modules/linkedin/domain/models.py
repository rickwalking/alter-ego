"""The connection of a company, and the post of one carousel in one language."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from rag_backend.modules.linkedin.constants import (
    CLAIM_LIFETIME,
    FURTHEST_SCHEDULE,
    TEXT_MAX_CHARS,
    WARN_BEFORE_END,
    PostLanguage,
    PostState,
    Problem,
)


class LinkedInProblemError(Exception):
    """Something did not happen, and nothing was posted."""

    def __init__(self, problem: Problem) -> None:
        super().__init__(problem.value)
        self.problem = problem


class AnswerLostError(Exception):
    """LinkedIn may have posted, but its answer never came."""


@dataclass(frozen=True)
class Grant:
    """What LinkedIn hands over once a person agreed. The token is never shown."""

    token: str = field(repr=False)
    ends_at: datetime
    scopes: frozenset[str]


@dataclass(frozen=True)
class Member:
    """The person whose profile is connected."""

    member_id: str
    name: str


@dataclass(frozen=True, kw_only=True)
class Connection:
    """The LinkedIn profile one company publishes on."""

    company_key: str
    member: Member
    ends_at: datetime
    token: str = field(repr=False)

    def works(self, at: datetime) -> bool:
        """LinkedIn still takes the token at that moment."""
        return at < self.ends_at

    def ends_soon(self, now: datetime) -> bool:
        """A person should connect again within days."""
        return self.ends_at - now <= WARN_BEFORE_END


@dataclass(frozen=True)
class Visitor:
    """Who asked for a connection, and for which company."""

    user_id: str
    company_key: str


@dataclass(frozen=True)
class PostKey:
    """One carousel in one language."""

    project_id: str
    language: PostLanguage


@dataclass(frozen=True, kw_only=True)
class Post:
    """What happened to a carousel on LinkedIn so far."""

    state: PostState = PostState.NONE
    scheduled_at: datetime | None = None
    urn: str = ""
    problem: Problem | None = None


@dataclass(frozen=True, kw_only=True)
class Ask:
    """A person wants this carousel on LinkedIn, now or at a time.

    ``looked`` says that they looked on LinkedIn after an answer got lost.
    """

    key: PostKey
    company_key: str
    user_id: str
    at: datetime | None = None
    looked: bool = False

    @property
    def replaces(self) -> frozenset[PostState]:
        """The states this ask may start from again."""
        again = {PostState.SCHEDULED, PostState.FAILED}
        return frozenset(again | {PostState.UNKNOWN} if self.looked else again)


@dataclass(frozen=True, kw_only=True)
class Claimed:
    """A post one sender alone works on. ``claim_id`` proves it."""

    key: PostKey
    claim_id: str
    company_key: str
    user_id: str | None


@dataclass(frozen=True)
class Material:
    """What a post is made of."""

    text: str
    title: str
    pdf: bytes = field(repr=False)


def checked_text(text: str | None) -> str:
    """The saved text, or why it cannot be posted."""
    found = (text or "").strip()
    if not found:
        raise LinkedInProblemError(Problem.TEXT_MISSING)
    if len(found) > TEXT_MAX_CHARS:
        raise LinkedInProblemError(Problem.TEXT_TOO_LONG)
    return found


def checked_time(ask: Ask, connection: Connection, now: datetime) -> datetime:
    """When to post, or why not then."""
    if ask.at is None:
        return now
    if ask.at <= now:
        raise LinkedInProblemError(Problem.TIME_PAST)
    if ask.at > now + FURTHEST_SCHEDULE:
        raise LinkedInProblemError(Problem.TIME_TOO_FAR)
    if not connection.works(ask.at + CLAIM_LIFETIME):
        raise LinkedInProblemError(Problem.CONNECTION_ENDS_BEFORE)
    return ask.at


def refusal_of(post: Post) -> Problem:
    """Why a post cannot be asked for again."""
    if post.state is PostState.UNKNOWN:
        return Problem.LOOK_FIRST
    return Problem.ALREADY_SENT


__all__ = [
    "AnswerLostError",
    "Ask",
    "Claimed",
    "Connection",
    "Grant",
    "LinkedInProblemError",
    "Material",
    "Member",
    "Post",
    "PostKey",
    "Visitor",
    "checked_text",
    "checked_time",
    "refusal_of",
]
