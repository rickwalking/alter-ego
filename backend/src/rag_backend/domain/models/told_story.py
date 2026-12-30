"""Written texts, next to everything they may tell about their author."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.models.source_page import SourcePage
from rag_backend.domain.models.text_revision import SlideText


@dataclass(frozen=True)
class StoryToCheck:
    """The texts to read, what the author told or asked, the facts, the voice
    and the pages the plan was made from.
    """

    texts: tuple[SlideText, ...]
    told: tuple[str, ...] = ()
    facts: str = ""
    voice: str = ""
    pages: tuple[SourcePage, ...] = ()


__all__ = ["StoryToCheck"]
