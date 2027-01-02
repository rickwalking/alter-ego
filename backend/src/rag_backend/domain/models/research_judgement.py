"""What the researcher thinks of the sources, and of what a person wrote about them."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from rag_backend.domain.models.source_page import SourcePage

MAX_RESEARCH_QUESTIONS = 3
MAX_CORRECTIONS = 8
CORRECTION_MAX_CHARS = 300


@dataclass(frozen=True)
class Home:
    """Where the readers of a carousel live, and the language they read."""

    country: str
    language: str


@dataclass(frozen=True, kw_only=True)
class ResearchToJudge:
    """The topic and its sources; ``wish`` is what a person wrote about them.

    Without a ``home``, sources from any country count the same. ``business`` is what
    the company that signs the carousel does; with it, the judge also says who stands
    behind each source.
    """

    topic: str
    brief: str
    sources: list[dict[str, str]] = field(default_factory=list)
    wish: str = ""
    home: Home | None = None
    business: str = ""


@dataclass(frozen=True)
class SourceFit:
    """The 0-based sources about the topic, and searches that could find more.

    For a company, ``primary``, ``neutral`` and ``rivals`` say who stands behind them,
    and ``is_ruled`` that a law, a public body or an official count decides the topic.
    """

    about: frozenset[int]
    questions: tuple[str, ...] = ()
    primary: frozenset[int] = frozenset()
    neutral: frozenset[int] = frozenset()
    rivals: frozenset[int] = frozenset()
    is_ruled: bool = False


@dataclass(frozen=True)
class ResearchWish:
    """What a person wants from the research.

    ``remove`` are 0-based sources; ``said`` is a question back when the feedback does
    not say what is missing.
    """

    remove: frozenset[int] = frozenset()
    questions: tuple[str, ...] = ()
    summarize_again: bool = False
    said: str = ""


class WishMet(StrEnum):
    """How much of what a person asked for the research has."""

    ALL = "all"
    PART = "part"
    NONE = "none"


@dataclass(frozen=True, kw_only=True)
class ResearchToSettle:
    """The finished research, read once more before anybody writes from it.

    ``wish`` is what a person wrote about the research as it was before, and ``earlier``
    are the corrections that already hold. ``pages`` are the texts of the sources.
    """

    topic: str
    brief: str
    facts: str
    wish: str = ""
    earlier: tuple[str, ...] = ()
    pages: tuple[SourcePage, ...] = ()


@dataclass(frozen=True)
class SettledResearch:
    """What every text must respect, how much of the wish is met, and what to say."""

    corrections: tuple[str, ...] = ()
    met: WishMet = WishMet.ALL
    said: str = ""


__all__ = [
    "CORRECTION_MAX_CHARS",
    "MAX_CORRECTIONS",
    "MAX_RESEARCH_QUESTIONS",
    "Home",
    "ResearchToJudge",
    "ResearchToSettle",
    "ResearchWish",
    "SettledResearch",
    "SourceFit",
    "WishMet",
]
