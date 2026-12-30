"""Which runs get a cover that was found, and which photo may be one. No I/O.

A model says what it sees on each photo; the rules here decide. It is normal that no
photo passes them: a wrong picture is worse than none.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from rag_backend.domain.constants.content_mode import CONTENT_MODE_NEWS_ANALYSIS
from rag_backend.domain.content_mode import is_pov_news
from rag_backend.modules.autopilot.domain.topic_text import contains_url

_WORD = re.compile(r"\w+")
_PLAIN = re.compile(r"[^\W_](?:[ .,'&+-]{0,2}[^\W_])+[.]?")
_LEAST_COVER = 6


@dataclass(frozen=True, kw_only=True)
class KeywordSet:
    """The words of one search, in both languages."""

    pt: str
    en: str


@dataclass(frozen=True, kw_only=True)
class CoverSubject:
    """What the carousel is about, as far as its cover must know.

    ``shown_lately`` are photos of earlier covers, which are not searched again.
    """

    topic_id: str
    owner_id: str
    title: str
    angle: str
    brief: str
    keywords: tuple[KeywordSet, ...] = ()
    shown_lately: frozenset[PhotoFound] = frozenset()

    @property
    def words(self) -> str:
        """Everything the news says about itself."""
        return "\n".join((self.title, self.angle, self.brief))


@dataclass(frozen=True, kw_only=True)
class PhotoFound:
    """A photo by its library and its name there."""

    source: str
    title: str


@dataclass(frozen=True, kw_only=True)
class PhotoSeen:
    """A photo to look at: what its library says and a small copy of it."""

    found: PhotoFound
    about: str
    small: bytes


class Medium(StrEnum):
    """What kind of picture it is."""

    PHOTO = "photo"
    DRAWING = "drawing"
    SCREEN = "screen"
    TEXT = "text"


class People(StrEnum):
    """Who can be recognised on it."""

    NONE = "none"
    FAR = "far"
    NAMED = "named"
    PRIVATE = "private"


class Link(StrEnum):
    """What the picture has to do with the news."""

    SAME = "same"
    KIND = "kind"
    LOOSE = "loose"
    NONE = "none"


@dataclass(frozen=True, kw_only=True)
class Look:
    """What a model saw on one photo. ``faces`` counts everybody one could recognise."""

    number: int
    shows: str
    medium: Medium
    people: People
    faces: int
    link: Link
    cover: int
    who: str = ""
    others: tuple[str, ...] = ()
    problem: str = ""


_ORDER = {Link.SAME: 0, Link.KIND: 1}


def finds_cover(content_mode: str | None, keywords: Sequence[KeywordSet] = ()) -> bool:
    """News always, whether or not it was asked for; anything else when it was."""
    news = content_mode in {None, CONTENT_MODE_NEWS_ANALYSIS}
    return news or is_pov_news(content_mode or "") or bool(keywords)


def are_plain_words(text: str) -> bool:
    """Whether ``text`` is only words: no address, no sign a search may obey."""
    return not contains_url(text) and _PLAIN.fullmatch(text) is not None


def may_be_cover(look: Look, subject: CoverSubject) -> bool:
    """Whether the photo may be shown to the owner as the cover of this news."""
    return (
        look.medium is Medium.PHOTO
        and look.link in _ORDER
        and look.cover >= _LEAST_COVER
        and not look.problem.strip()
        and not any(not _is_named(other, subject.words) for other in look.others)
        and _people_are_fine(look, subject)
    )


def best_first(looks: Sequence[Look], subject: CoverSubject) -> list[Look]:
    """The photos that may be the cover: of the news itself first, then by its look."""
    fit = [each for each in looks if may_be_cover(each, subject)]
    return sorted(fit, key=lambda each: (_ORDER[each.link], -each.cover))


def _people_are_fine(look: Look, subject: CoverSubject) -> bool:
    """Nobody to recognise, or alone a person the news itself names."""
    if look.people is People.NAMED:
        named = bool(look.who.strip()) and _is_named(look.who, subject.words)
        return named and look.faces == 1
    return look.people is not People.PRIVATE and look.faces == 0


def _is_named(name: str, text: str) -> bool:
    """Whether every word of ``name`` is in ``text``."""
    wanted, there = _plain(name), set(_plain(text))
    return bool(wanted) and all(word in there for word in wanted)


def _plain(text: str) -> list[str]:
    apart = unicodedata.normalize("NFKD", text.casefold())
    return _WORD.findall("".join(s for s in apart if not unicodedata.combining(s)))


__all__ = [
    "CoverSubject",
    "KeywordSet",
    "Link",
    "Look",
    "Medium",
    "People",
    "PhotoFound",
    "PhotoSeen",
    "are_plain_words",
    "best_first",
    "finds_cover",
    "may_be_cover",
]
