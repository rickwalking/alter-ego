"""A company's news carousel names its sources, and its cover repeats none.

Gherkin: tests/features/company_looks_and_sources_ae0825.feature
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import replace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
    brief_for_project,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
    generate_outline_for_mode,
    known_sources,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.domain.citations import without_repeated_cover_source
from rag_backend.domain.company_documents import document_source
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from tests.support.company_families import company_profile, company_project
from tests.support.family_deck import family_project
from tests.support.served_companies import serve_companies

_COUNT = 8
_NEWS = 2
_LAW = {"source_id": "S1", "label": "Lei nº 15.040/2024"}
_BROKER = {"source_id": "S2", "label": "Outra Corretora"}
_SOURCES = [
    {"content": "A lei vale desde 11/12/2025.", "url": "https://planalto.gov.br/l"},
    {"content": "A corretora comenta a lei.", "url": "https://outra.example/b"},
]
_ASKED = "Este carrossel mostra de onde vêm os fatos"


@pytest.fixture(autouse=True)
def _clean(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    serve_companies(monkeypatch)
    get_ai_response_cache().clear()
    yield
    get_ai_response_cache().clear()


def _brief(*, is_company: bool = True, mode: str = "news_analysis") -> ContentModeBrief:
    fields = {
        "content_mode": mode,
        "presentation_policy_version": "hero_lower_third_v5",
        "slide_count": _COUNT,
    }
    if is_company:
        return brief_for_project(company_project(None, company_profile(), **fields))
    return brief_for_project(replace(family_project(""), **fields))


def _request(
    brief: ContentModeBrief, sources: list[dict[str, str]]
) -> ModeOutlineRequest:
    given = EditorialWorkflowStartInput(
        topic="t", audience="a", brief="b", sources=sources
    )
    return ModeOutlineRequest(workflow_input=given, brief=brief)


def _answer(**cited: dict[str, str]) -> MagicMock:
    """A plan; ``s2=...`` is what slide 2 cites."""
    slides = [
        {"title": f"Título {n}", "key_points": ["p"]}
        | ({"citation": cited[f"s{n}"]} if f"s{n}" in cited else {})
        for n in range(1, _COUNT + 1)
    ]
    return MagicMock(content=json.dumps(slides))


async def _planned(
    request: ModeOutlineRequest, *answers: MagicMock
) -> tuple[list[dict[str, object]], list[str]]:
    """The plan, and each prompt it took."""
    llm = MagicMock(ainvoke=AsyncMock(side_effect=answers))
    agent = OutlineAgent(llm)
    with patch.object(agent, "radar_hook_candidates", AsyncMock(return_value=[])):
        outline = await generate_outline_for_mode(agent, request)
    sent = [call.args[0] for call in llm.ainvoke.await_args_list]
    return outline, [
        each if isinstance(each, str) else str(each[-1].content) for each in sent
    ]


# Scenario: A news carousel names its sources
async def test_a_news_plan_without_a_source_is_asked_for_again() -> None:
    bare = _answer(s6=_LAW)
    cited = _answer(s2=_LAW, s6=_LAW)
    outline, prompts = await _planned(_request(_brief(), _SOURCES), bare, cited)
    assert outline[_NEWS - 1]["citation"] == _LAW
    assert _ASKED in prompts[0]
    assert "S1, S2" in prompts[0]
    assert "[S1] " in prompts[0]
    assert "planalto.gov.br" in prompts[0]
    assert "without a usable source: 2." in prompts[1]


# Scenario: A news carousel names its sources
def test_the_source_is_on_the_drawn_slide() -> None:
    project = company_project("parede_de_numeros", company_profile())
    slides = [SlideData(2, "summary", "Título", "Texto.", citation=_LAW)]
    page = run_design(project, slides, template=CarouselTemplateBuilder())
    assert "Fonte: Lei nº 15.040/2024" in page


# Scenario: News without a source to name is still planned
@pytest.mark.parametrize("sources", [[], [{"content": "https://gov.br/lei"}]])
async def test_news_without_sources_is_planned(sources: list[dict[str, str]]) -> None:
    outline, prompts = await _planned(_request(_brief(), sources), _answer())
    assert len(outline) == _COUNT
    assert len(prompts) == 1
    assert _ASKED not in prompts[0]


# Scenario: News without a source to name is still planned
@pytest.mark.parametrize("checks_claims", [True, False])
def test_a_document_of_the_company_backs_no_checked_news(checks_claims: bool) -> None:
    documents = [document_source("Manual", ["A franquia é de 10%."])]
    request = _request(_brief(), documents)
    request = replace(request, checks_claims=checks_claims)
    assert request.cites_sources is not checks_claims
    assert known_sources(request) == (() if checks_claims else ("S1",))


# Scenario: News of the personal studio is planned as before
async def test_personal_news_is_not_asked_for_sources() -> None:
    request = _request(_brief(is_company=False), _SOURCES)
    assert not request.cites_sources
    outline, prompts = await _planned(request, _answer(s1=_LAW, s2=_LAW))
    assert _ASKED not in prompts[0]
    assert "[S1]" not in prompts[0]
    assert outline[0]["citation"] == _LAW


# Scenario: News without a source to name is still planned
def test_only_a_news_plan_asks_for_it() -> None:
    assert _brief().names_sources
    assert not _brief(mode="educational").names_sources


# Scenario: The cover leaves the source to the slide with the fact
async def test_the_cover_repeats_no_source() -> None:
    answer = _answer(s1=_BROKER, s2=_LAW, s3=_BROKER, s6=_LAW)
    outline, _ = await _planned(_request(_brief(), _SOURCES), answer)
    assert "citation" not in outline[0]
    assert outline[2]["citation"] == _BROKER


# Scenario: The cover leaves the source to the slide with the fact
def test_a_source_only_the_cover_names_stays() -> None:
    cover = {"title": "T", "citation": _BROKER}
    plan = [cover, {"title": "U", "citation": _LAW}, {"title": "V"}]
    assert without_repeated_cover_source(plan) == plan
    bare = [{"title": "T"}, {"title": "U", "citation": _LAW}]
    assert without_repeated_cover_source(bare) == bare
    assert without_repeated_cover_source([]) == []
