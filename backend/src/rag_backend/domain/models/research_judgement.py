"""What the researcher thinks of the sources, and of what a person wrote about them."""

from __future__ import annotations

from dataclasses import dataclass, field

MAX_RESEARCH_QUESTIONS = 3


@dataclass(frozen=True, kw_only=True)
class ResearchToJudge:
    """The topic and its sources; ``wish`` is what a person wrote about them."""

    topic: str
    brief: str
    sources: list[dict[str, str]] = field(default_factory=list)
    wish: str = ""


@dataclass(frozen=True)
class SourceFit:
    """The 0-based sources about the topic, and searches that could find more."""

    about: frozenset[int]
    questions: tuple[str, ...] = ()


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


__all__ = [
    "MAX_RESEARCH_QUESTIONS",
    "ResearchToJudge",
    "ResearchWish",
    "SourceFit",
]
