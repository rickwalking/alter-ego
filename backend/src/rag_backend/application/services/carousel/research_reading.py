"""Read the chosen pages before anybody writes from them.

A search gives two lines of a page. They show that it is about the subject, not what it
says, and slides made from them repeat the same two lines. The page of a seller is not
opened: more of its text would bring its claims and its name to the writers.

Some pages refuse to be read, are gone or are empty. So a few more than needed are
opened, and one that gave its text goes before one that did not.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_URL
from rag_backend.domain.constants.research_enrichment import (
    MAX_URL_SOURCES_SCRAPED,
)
from rag_backend.domain.constants.url_safety import RESEARCH_WHOLE_MAX_CHARS
from rag_backend.domain.protocols import ResearchEnrichmentParams, ResearchTool
from rag_backend.domain.source_standing import (
    SourceStanding,
    is_rival,
    standing_of,
)
from rag_backend.modules.studio_companies import StoredText, Wanted, find_passages

_CONTENT, _TYPE, _URL = "content", "source_type", "url"
_APART = "\n\n"
MOST_PARTS = 4
"""How many parts of one page are kept, about five thousand characters together."""


MOST_OPENED = MAX_URL_SOURCES_SCRAPED
"""How many pages are opened to find the ones that can be read."""


@dataclass(frozen=True)
class ToRead:
    """The pages, the best first, what to look for in them, and how many to keep."""

    pages: Sequence[dict[str, str]]
    wanted: Wanted
    most: int


class PageReader(Protocol):
    """Opens the pages it is given."""

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], params: ResearchEnrichmentParams
    ) -> list[dict[str, str]]: ...


def _to_open(page: dict[str, str]) -> dict[str, str]:
    """The page as an address to read, unless a seller of the same thing wrote it."""
    if is_rival(page) or not page.get(_URL):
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


def _place(page: dict[str, str], given: dict[str, str]) -> int:
    """Pages with their text first and sellers last.

    Whoever makes the rule stays in front unread: no other page can stand for it.
    """
    if is_rival(page):
        return 2
    has_text = page[_CONTENT] != given[_CONTENT]
    return 0 if has_text or standing_of(page) is SourceStanding.PRIMARY else 1


async def read_pages(
    reader: PageReader, tool: ResearchTool | None, asked: ToRead
) -> list[dict[str, str]]:
    """The best pages with who published them, and with their parts about the subject.

    A page that does not open keeps the two lines the search gave.
    """
    pages = asked.pages[: max(asked.most, MOST_OPENED)]
    if not pages:
        return []
    params = ResearchEnrichmentParams(
        topic="", research_tool=tool, read_most=RESEARCH_WHOLE_MAX_CHARS
    )
    read = await reader.enrich_research_sources([_to_open(p) for p in pages], params)
    found = [
        _as_found(page, each, asked.wanted)
        for page, each in zip(pages, read, strict=True)
    ]
    places = [_place(page, given) for page, given in zip(found, pages, strict=True)]
    order = sorted(range(len(found)), key=places.__getitem__)
    return [found[at] for at in order[: asked.most]]


__all__ = ["MOST_OPENED", "ToRead", "read_pages", "wanted_of"]
