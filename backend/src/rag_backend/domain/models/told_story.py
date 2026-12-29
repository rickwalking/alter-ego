"""Written texts, next to everything they may tell about their author."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.models.text_revision import SlideText


@dataclass(frozen=True)
class StoryToCheck:
    """The texts to read, what the author told or asked, the facts and the voice."""

    texts: tuple[SlideText, ...]
    told: tuple[str, ...] = ()
    facts: str = ""
    voice: str = ""


__all__ = ["StoryToCheck"]
