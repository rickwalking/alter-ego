"""The topic search asks only engines that answer the question.

Gherkin: tests/features/search_engines_ae0726.feature
"""

from __future__ import annotations

from itertools import chain

import pytest
from ddgs.engines import ENGINES

from rag_backend.application.services.tools.research_tool import (
    PlaywrightResearchTool,
)
from rag_backend.domain.constants.research_enrichment import WEB_SEARCH_ENGINES


class _Library:
    """The search library: what it was asked, and two rows, one without an address."""

    def __init__(self) -> None:
        self.asked: dict[str, object] = {}

    def __enter__(self) -> _Library:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def text(self, query: str, **options: object) -> list[dict[str, str]]:
        self.asked = {"query": query, **options}
        return [
            {"href": "https://example.com/mac", "title": "Mac", "body": "Rent one"},
            {"title": "No address", "body": "Dropped"},
        ]


@pytest.mark.unit
class TestSearchEngines:
    @pytest.mark.asyncio
    async def test_yahoo_is_not_asked(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Scenario: The engine that answers with unrelated pages is not asked
        library = _Library()
        monkeypatch.setattr("ddgs.DDGS", lambda: library)
        hits = await PlaywrightResearchTool.search_web("Alugar um Mac Studio", [])
        assert library.asked["backend"] == ",".join(WEB_SEARCH_ENGINES[0])
        assert not {"yahoo", "auto", "all"} & set(chain(*WEB_SEARCH_ENGINES))
        assert library.asked["query"] == "Alugar um Mac Studio"
        assert hits == [
            {"url": "https://example.com/mac", "title": "Mac", "snippet": "Rent one"}
        ]

    def test_the_library_knows_every_engine(self) -> None:
        # Scenario: Every engine named is one the search library knows
        assert set(chain(*WEB_SEARCH_ENGINES)) <= set(ENGINES["text"])
