"""Who signs a carousel: the public name, handle, site, photo and closing sentences.

A persona may have one. A new carousel keeps the one of its persona, so a later change
of the persona, or no change at all, leaves the carousel as it is. A value that is not
there is left out of the slides; it is never taken from the owner of the studio.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from rag_backend.domain.constants import LANGUAGE_EN
from rag_backend.domain.constants.carousel_cta import (
    CTA_GOAL_COMMENT,
    CTA_GOAL_SEND,
    DEFAULT_CTA_GOAL,
)

HANDLE_PLACE = "{handle}"
MAX_NAME_CHARS = 60
MAX_PHOTO_CHARS = 200_000
NO_PHOTO = "none"
"""What a slide's signature says when it shows no photo at all."""

PublicName = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=MAX_NAME_CHARS)
]
PublicHandle = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^@?[A-Za-z0-9._-]{0,30}$")
]
PublicSite = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[^\s<>\"']{0,80}$")
]
PhotoData = Annotated[
    str,
    StringConstraints(
        pattern=r"^data:image/jpeg;base64,[A-Za-z0-9+/=]+$", max_length=MAX_PHOTO_CHARS
    ),
]
ClosingSentence = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=120)
]
Goal = Literal["follow", "send", "comment"]
Closing = dict[Literal["pt", "en"], dict[Goal, ClosingSentence]]

_FOLLOW_ONE = {
    False: "Siga {handle} para ver os próximos.",
    True: "Follow {handle} for the next ones.",
}
_PLAIN = {
    DEFAULT_CTA_GOAL: ("Siga para ver os próximos.", "Follow for the next ones."),
    CTA_GOAL_SEND: (
        "Mande para quem precisa ler isto.",
        "Send this to someone who needs it.",
    ),
    CTA_GOAL_COMMENT: (
        "Conte nos comentários o que você acha.",
        "Tell me what you think in the comments.",
    ),
}
"""What a carousel closes with when its persona has no sentence of its own."""


class AuthorIdentity(BaseModel):
    """How a persona signs; an empty value is one it does not have."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: PublicName = ""
    handle: PublicHandle = ""
    website: PublicSite = ""
    photo: PhotoData | None = None
    closing: Closing = Field(default_factory=dict)
    owns_studio: bool = False
    """The studio's own persona: what it leaves empty is the studio's."""

    @property
    def is_empty(self) -> bool:
        """Whether nobody filled anything in."""
        sentences = [each for own in self.closing.values() for each in own.values()]
        return not any((self.name, self.handle, self.website, self.photo, *sentences))


def author_identity(raw: object) -> AuthorIdentity | None:
    """The stored identity; None when there is none.

    One that cannot be read counts as an empty one: a persona never signs as the studio
    by accident.
    """
    if not isinstance(raw, Mapping):
        return None
    known = {name: raw[name] for name in AuthorIdentity.model_fields if name in raw}
    try:
        return AuthorIdentity.model_validate(known)
    except ValidationError:
        return AuthorIdentity()


def _byline(parts: Sequence[str], language: str) -> str:
    signed = " · ".join(part for part in parts if part)
    return f"{'By' if language == LANGUAGE_EN else 'Por'} {signed}" if signed else ""


def with_byline(text: str, parts: Sequence[str], language: str) -> str:
    """``text`` signed in a line of its own, before the hashtags that end it."""
    byline = _byline(parts, language)
    if not byline or not text.strip():
        return text
    body, tags = _without_tags(text.rstrip())
    return "\n\n".join(part for part in (body, byline, tags) if part)


def with_other_byline(
    text: str, change: tuple[Sequence[str], Sequence[str]], language: str
) -> str:
    """``text`` signed otherwise: ``change`` is what the line said and says now.

    A line that a person changed or took out stays that way.
    """
    before, after = change
    old, new = _byline(before, language), _byline(after, language)
    if not old:
        return with_byline(text, after, language)
    blocks = text.split("\n\n")
    if old == new or old not in blocks:
        return text
    kept = [new if block == old else block for block in blocks]
    return "\n\n".join(block for block in kept if block)


def _without_tags(text: str) -> tuple[str, str]:
    body, _, last = text.rpartition("\n")
    words = last.split()
    if words and all(word.startswith("#") and word.strip("#") for word in words):
        return body.rstrip(), last.strip()
    return text, ""


def closing_sentence(
    closing: Mapping[str, Mapping[str, str]], goal: str | None, language: str
) -> str:
    """The persona's own sentence for the goal; empty without one."""
    wanted = LANGUAGE_EN if language == LANGUAGE_EN else "pt"
    name = goal if goal in _PLAIN else DEFAULT_CTA_GOAL
    return closing.get(wanted, {}).get(str(name), "").strip()


def with_handle(sentence: str, handle: str, wanted: tuple[str | None, str]) -> str:
    """``sentence`` with the handle in its place, or one that needs none.

    ``wanted`` is the goal and the language, for a sentence that is missing or that
    would name nobody.
    """
    goal, english = wanted[0], wanted[1] == LANGUAGE_EN
    named = f"@{handle.lstrip('@')}" if handle.strip("@") else ""
    known = goal if goal in _PLAIN else DEFAULT_CTA_GOAL
    if not sentence and named and known == DEFAULT_CTA_GOAL:
        sentence = _FOLLOW_ONE[english]
    if not sentence or (HANDLE_PLACE in sentence and not named):
        return _PLAIN[str(known)][english]
    return sentence.replace(HANDLE_PLACE, named)


__all__ = [
    "MAX_NAME_CHARS",
    "NO_PHOTO",
    "AuthorIdentity",
    "Closing",
    "PublicHandle",
    "PublicName",
    "PublicSite",
    "author_identity",
    "closing_sentence",
    "with_byline",
    "with_handle",
    "with_other_byline",
]
