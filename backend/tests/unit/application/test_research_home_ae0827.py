"""The research of a company fits the country and the language of its readers.

Gherkin: tests/features/research_and_texts_ae0827.feature
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from rag_backend.application.services.carousel import research_again as again
from rag_backend.application.services.carousel import research_sources as sources_of
from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.research_again import (
    MoreResearch,
    research_again,
)
from rag_backend.application.services.carousel.research_home import home_first, home_of
from rag_backend.application.services.carousel.research_sources import (
    FirstResearch,
    first_research,
)
from rag_backend.application.services.tools.research_tool import PlaywrightResearchTool
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.constants.research_enrichment import SOURCE_TYPE_WEB_SEARCH
from rag_backend.domain.models.research_judgement import (
    Home,
    ResearchToJudge,
    ResearchWish,
    SourceFit,
)
from rag_backend.domain.protocols import ResearchEnrichmentParams
from rag_backend.modules.business_profile import deployed_profile

pytestmark = pytest.mark.unit

_BRAZIL = Home(country="Brazil", language="Brazilian Portuguese")
_ENGLISH = "8 facts about life insurance that you need to know when you buy it"
_PORTUGUESE = "O que você precisa saber quando contrata um seguro de vida"


def _company(*locales: str) -> ClaimsPolicy:
    profile = deployed_profile().model_copy(
        update={"key": "corretora", "locales": locales}
    )
    return ClaimsPolicy(profile)


def _page(title: str, number: int = 0) -> dict[str, str]:
    return {
        "title": title,
        "content": title,
        "url": f"https://a.com/{number}/{title[:3]}",
        "source_type": SOURCE_TYPE_WEB_SEARCH,
    }


class _Researcher:
    """Finds nothing for the topic and ``found`` for a question; all of it fits."""

    def __init__(self, *found: dict[str, str]) -> None:
        self.found, self.judged = found, list[ResearchToJudge]()
        self.synthesize_research = AsyncMock(return_value=[])
        self.update_state = AsyncMock()

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], params: ResearchEnrichmentParams
    ) -> list[dict[str, str]]:
        return [*sources, *(self.found if params.topic == "mais" else ())]

    async def judge_sources(self, request: ResearchToJudge) -> SourceFit:
        self.judged.append(request)
        return SourceFit(frozenset(range(len(request.sources))), ("mais",))

    async def read_research_wish(self, request: ResearchToJudge) -> ResearchWish:
        self.judged.append(request)
        return ResearchWish(questions=("mais",))

    async def settle_research(self, _request: object) -> None:
        raise TimeoutError


def _is_for(monkeypatch: pytest.MonkeyPatch, policy: ClaimsPolicy) -> None:
    for module in (sources_of, again):
        monkeypatch.setattr(
            module, "start_claims_policy", AsyncMock(return_value=policy)
        )


async def _first(researcher: _Researcher) -> list[str]:
    given = EditorialWorkflowStartInput(
        topic="seguro", audience="a", brief="b", sources=[]
    )
    request = FirstResearch(
        project_id="p1", workflow_input=given, research_tool=AsyncMock()
    )
    found = await first_research(researcher, request)
    return [source["title"] for source in found.sources]


# Scenario: The searches of a company are in the language of its readers
# Scenario: The personal studio reads the whole world
def test_only_a_company_has_a_home() -> None:
    assert home_of(_company("pt-BR", "en")) == _BRAZIL
    assert home_of(_company("en", "pt-BR")) is None
    assert home_of(ClaimsPolicy(deployed_profile())) is None
    assert home_of(ClaimsPolicy()) is None


# Scenario: Pages in English come last for a company
async def test_pages_in_portuguese_are_taken_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _is_for(monkeypatch, _company("pt-BR", "en"))
    found = [_page(_ENGLISH, 1), *(_page(_PORTUGUESE, n) for n in range(2, 5))]
    researcher = _Researcher(*found)
    assert await _first(researcher) == [_PORTUGUESE] * 3
    assert [each.home for each in researcher.judged] == [_BRAZIL, _BRAZIL]


def test_without_a_home_the_order_stays() -> None:
    pages = [_page(_ENGLISH), _page(_PORTUGUESE)]
    assert home_first(pages, None) == pages
    assert home_first(pages, _BRAZIL) == pages[::-1]


# Scenario: The personal studio reads the whole world
async def test_the_personal_studio_takes_pages_as_they_come(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _is_for(monkeypatch, ClaimsPolicy(deployed_profile()))
    researcher = _Researcher(_page(_ENGLISH), _page(_PORTUGUESE))
    assert await _first(researcher) == [_ENGLISH, _PORTUGUESE]
    assert [each.home for each in researcher.judged] == [None, None]


# Scenario: What a person asks of a company's research stays at home
async def test_a_wish_is_read_for_the_country_of_the_company(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _is_for(monkeypatch, _company("pt-BR", "en"))
    researcher = _Researcher(_page(_PORTUGUESE))
    prior = {"current_phase": PHASE_RESEARCH, "brief": {"topic": "seguro"}}
    request = MoreResearch(
        project_id="p1", action=REVIEW_ACTION_REVISE, feedback="Quero a lei"
    )
    await research_again(researcher, prior, request)
    assert [each.home for each in researcher.judged] == [_BRAZIL, _BRAZIL]


# Scenario: A query in Portuguese is searched from Brazil
@pytest.mark.parametrize(
    ("query", "region"),
    [
        ("Coisas que quase ninguém sabe sobre seguro de vida", "br-pt"),
        ("life insurance facts", "us-en"),
    ],
)
async def test_the_engines_learn_the_region(
    monkeypatch: pytest.MonkeyPatch, query: str, region: str
) -> None:
    asked: dict[str, object] = {}

    class _Library:
        def __enter__(self) -> _Library:
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def text(self, _query: str, **options: object) -> list[dict[str, str]]:
            asked.update(options)
            return [{"href": "https://a.com"}]

    monkeypatch.setattr("ddgs.DDGS", _Library)
    await PlaywrightResearchTool.search_web(query, [])
    assert asked["region"] == region
