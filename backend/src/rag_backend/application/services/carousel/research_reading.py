"""Read the pages of a public body before anybody writes from them.

A search gives two lines of a page. They show that a law is about the subject, not what
it says, and a slide that names the law must rest on its words.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_URL
from rag_backend.domain.constants.url_safety import RESEARCH_WHOLE_MAX_CHARS
from rag_backend.domain.protocols import ResearchEnrichmentParams, ResearchTool
from rag_backend.domain.source_standing import SourceStanding, standing_of
from rag_backend.modules.studio_companies import StoredText, Wanted, find_passages

_CONTENT, _TYPE, _URL = "content", "source_type", "url"
_APART = "\n\n"
MOST_PARTS = 4
"""How many parts of one page are kept, about five thousand characters together."""


class PageReader(Protocol):
    """Opens the pages it is given."""

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], params: ResearchEnrichmentParams
    ) -> list[dict[str, str]]: ...


def _to_open(page: dict[str, str]) -> dict[str, str]:
    """The page as an address to read, when the one who makes the rule wrote it."""
    if standing_of(page) is not SourceStanding.PRIMARY or not page.get(_URL):
        return page
    return {**page, _CONTENT: page[_URL], _TYPE: SOURCE_TYPE_URL}


def _as_found(
    page: dict[str, str], read: dict[str, str], wanted: Wanted
) -> dict[str, str]:
    """What the search said of the page, and then its parts about the subject."""
    text = read.get(_CONTENT, "")
    kept = {**read, _CONTENT: page[_CONTENT], _TYPE: page[_TYPE]}
    if text in {page[_CONTENT], page.get(_URL)}:
        return kept
    found = find_passages([StoredText("", text)], wanted, MOST_PARTS)
    parts = [part for each in found for part in each.passages]
    return {**kept, _CONTENT: _APART.join([page[_CONTENT], *parts])}


def wanted_of(topic: str, said: str, pages: Sequence[dict[str, str]]) -> Wanted:
    """What to look for in a page that is opened, in the words all pages use for it.

    A law seldom has the words of the topic. Pages that explain it have both. Their words
    only help to find the right part of the law: nothing of them is given to a writer.
    """
    words = [said, *(page.get(_CONTENT, "") for page in pages)]
    return Wanted(topic, _APART.join(words))


async def read_pages(
    reader: PageReader,
    tool: ResearchTool | None,
    asked: tuple[Sequence[dict[str, str]], Wanted],
) -> list[dict[str, str]]:
    """The pages with who published them, and with the words of those that rule.

    A page that does not open keeps the two lines the search gave.
    """
    pages, wanted = asked
    if not pages:
        return []
    params = ResearchEnrichmentParams(
        topic="", research_tool=tool, read_most=RESEARCH_WHOLE_MAX_CHARS
    )
    read = await reader.enrich_research_sources([_to_open(p) for p in pages], params)
    return [
        _as_found(page, each, wanted) for page, each in zip(pages, read, strict=True)
    ]


__all__ = ["read_pages", "wanted_of"]
