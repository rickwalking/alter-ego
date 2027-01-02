"""Changing the texts of written slides the way a person asked, and nothing else."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.models.source_page import SourcePage


@dataclass(frozen=True)
class SlideText:
    """One text of one slide, and how long it may be."""

    slide: int
    language: str
    path: str
    text: str
    max_characters: int | None = None

    @property
    def place(self) -> tuple[int, str, str]:
        """Where the text is."""
        return self.slide, self.language, self.path


@dataclass(frozen=True, kw_only=True)
class TextRevisionRequest:
    """The texts a person read and what they asked for.

    ``open_slides`` are the ones the wish may reach, and ``named`` the ones it names to
    be changed; ``unknown`` are numbers it names that no slide has. ``facts`` is what
    the research found, ``pages`` what its sources say, ``own_story`` what the author
    told of themselves, and ``voice`` how the author writes.
    """

    topic: str
    texts: tuple[SlideText, ...]
    wish: str
    open_slides: frozenset[int]
    named: frozenset[int] = frozenset()
    unknown: tuple[int, ...] = ()
    earlier: tuple[str, ...] = ()
    facts: str = ""
    own_story: str = ""
    voice: str = ""
    pages: tuple[SourcePage, ...] = ()


@dataclass(frozen=True)
class TextRevision:
    """The texts that are different now, and what the writer says about them.

    ``anew`` is true when the person wants all texts written again, which is no change
    of single texts. ``refused`` is true when a part of the wish was not met.
    """

    changes: tuple[SlideText, ...] = ()
    said: str = ""
    refused: bool = False
    anew: bool = False


__all__ = ["SlideText", "TextRevision", "TextRevisionRequest"]
