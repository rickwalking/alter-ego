"""The topic search asks first the engine that answers.

Gherkin: tests/features/search_answers_ae0732.feature
"""

from __future__ import annotations

import pytest
from ddgs.exceptions import DDGSException

from rag_backend.application.services.tools.research_tool import (
    PlaywrightResearchTool,
)
from rag_backend.domain.constants.research_enrichment import WEB_SEARCH_ENGINES

_FIRST, _OTHERS = (",".join(group) for group in WEB_SEARCH_ENGINES)
_ROW = {"href": "https://example.com/a", "title": "A", "body": "Text"}
_PAGE = {"url": "https://example.com/a", "title": "A", "snippet": "Text"}
_BROKEN = {"href": "/go/v1/abc", "title": "B", "body": "Text"}


class _Library:
    """The search library: each group of engines gives its rows, or fails without any."""

    def __init__(self, answers: dict[str, list[dict[str, str]]]) -> None:
        self._answers = answers
        self.asked: list[str] = []

    def __enter__(self) -> _Library:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def text(self, _query: str, **options: object) -> list[dict[str, str]]:
        engines = str(options["backend"])
        self.asked.append(engines)
        if engines not in self._answers:
            raise DDGSException(f"timed out: {engines}")
        return self._answers[engines]


async def _search(
    monkeypatch: pytest.MonkeyPatch, library: _Library
) -> list[dict[str, str]]:
    monkeypatch.setattr("ddgs.DDGS", lambda: library)
    return await PlaywrightResearchTool.search_web("IA nas empresas", [])


@pytest.mark.unit
@pytest.mark.asyncio
class TestSearchAnswers:
    async def test_first_alone(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Scenario: The engine that answers is asked alone
        library = _Library({_FIRST: [_ROW], _OTHERS: [_BROKEN]})
        assert await _search(monkeypatch, library) == [_PAGE]
        assert library.asked == ["yandex"]

    async def test_first_fails(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Scenario: A first engine that fails does not end the search
        library = _Library({_OTHERS: [_ROW]})
        assert await _search(monkeypatch, library) == [_PAGE]
        assert library.asked == [_FIRST, _OTHERS]

    async def test_broken_links(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Scenario: A row without a full web address is not a page
        library = _Library({_FIRST: [_BROKEN], _OTHERS: [_BROKEN, _ROW]})
        assert await _search(monkeypatch, library) == [_PAGE]

    async def test_none_answers(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Scenario: No engine answers
        with pytest.raises(DDGSException, match=f"timed out: {_OTHERS}"):
            await _search(monkeypatch, _Library({}))

    async def test_only_broken_links(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Scenario: A row without a full web address is not a page
        library = _Library({_FIRST: [_BROKEN], _OTHERS: [_BROKEN]})
        assert await _search(monkeypatch, library) == []
