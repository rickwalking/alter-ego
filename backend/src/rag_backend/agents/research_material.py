"""The facts and the pages of a research, as the data a checker reads.

Both share the limit of facts. The facts come first, since they hold the corrections and
sum up every source, so no page can push them out. The pages share what is left: a short
one stays whole and what it does not need goes to the longer ones.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import structlog

from rag_backend.agents.input_sanitizer import sanitize_facts, without_injection
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.domain.constants.input_sanitizer import (
    LOG_PAGES_CUT,
    MAX_FACTS_CHARS,
    SOURCE_GOES_ON,
)
from rag_backend.domain.models.source_page import SourcePage

logger = structlog.get_logger(__name__)

_NO_TEXT = "-"


@dataclass(frozen=True)
class MaterialTags:
    """The marks around the facts and around each page, in the prompt's language."""

    facts: str
    page: str


def _shares(lengths: Sequence[int], room: int) -> list[int]:
    """How much of each text fits: the shortest whole first, the rest alike."""
    shares = [0] * len(lengths)
    waiting = len(lengths)
    for position in sorted(range(len(lengths)), key=lengths.__getitem__):
        shares[position] = min(lengths[position], room // waiting)
        room -= shares[position]
        waiting -= 1
    return shares


def _beginning(text: str, share: int) -> str:
    """The whole words of ``text`` that fit, and a note when it goes on."""
    if len(text) <= share:
        return text
    kept = text[:share].rpartition(" ")[0].strip()
    return f"{kept}\n{SOURCE_GOES_ON}"


def material(
    facts: str, pages: Sequence[SourcePage], tags: MaterialTags
) -> dict[str, object]:
    """The prompt variables: the facts, the pages, and whether a part is missing."""
    safe = sanitize_facts(facts)
    cleaned = [without_injection(page.text).strip() for page in pages]
    lengths = [len(text) for text in cleaned]
    room = MAX_FACTS_CHARS - len(safe.text)
    shares = _shares(lengths, room)
    cut = shares != lengths
    if cut:
        logger.warning(LOG_PAGES_CUT, characters=sum(lengths), kept=sum(shares))
    return {
        "facts": delimited(safe.text or _NO_TEXT, tags.facts),
        "pages": [
            {
                "number": page.number,
                "site": page.site,
                "text": delimited(_beginning(text, share), tags.page),
            }
            for page, text, share in zip(pages, cleaned, shares, strict=True)
        ],
        "incomplete": safe.cut or cut,
    }


__all__ = ["MaterialTags", "material"]
