"""The facts of a source go from the page to the slide, the caption and the blog.

Feature: real_sources_ae0782.feature
"""

from __future__ import annotations

from dataclasses import replace
from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.research_enrichment import enrich_sources
from rag_backend.application.services.blog.blog_brief import research_material
from rag_backend.application.services.blog.blog_generated_document import (
    GeneratedLanguages,
    build_generated_document,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.editorial_workflow_generators import (
    SlideDraftGenerationParams,
    generate_slide_drafts,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.research_synthesis import (
    synthesize_research,
)
from rag_backend.application.services.carousel.source_book import source_book
from rag_backend.application.services.carousel.source_settling import (
    planned_without_unknown,
    settle_sources,
    with_written,
)
from rag_backend.application.services.tools import research_tool
from rag_backend.application.services.tools.research_fetch import FetchedDocument
from rag_backend.application.services.tools.research_route_guard import (
    UnsafeResearchTargetError,
)
from rag_backend.domain.models import ResearchSourceType
from rag_backend.domain.models.blog_generation import DraftSection, GatedLanguage
from rag_backend.domain.models.news_quote import NewsQuote
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.page_details import PageDetails
from rag_backend.domain.protocols import ResearchEnrichmentParams

pytestmark = pytest.mark.unit

_PAGE = "https://example.com/post"
_FACTS = {
    "url": _PAGE,
    "publisher": "Jornal",
    "author": "Ana Lima",
    "published": "2026-03-05",
}
_SOURCE = {"title": "Agentes", "content": "Agentes cortam 40%.", **_FACTS}
_TYPED = {"title": "Nota", "content": "Eu testei por uma semana."}
_WRITTEN = "Corta 40%.\nFonte: conteúdo fornecido, 28/12/2026"


class _Tool:
    """A research tool whose page gives ``details``, or fails to."""

    def __init__(self, details: PageDetails | Exception) -> None:
        self.details = details

    async def scrape_url(self, _url: str) -> str:
        return "Agentes cortam 40%."

    async def search_web(
        self, _query: str, _types: list[ResearchSourceType]
    ) -> list[dict[str, str]]:
        return []

    async def page_details(self, _url: str) -> PageDetails:
        if isinstance(self.details, Exception):
            raise self.details
        return self.details


@pytest.fixture(autouse=True)
def _reachable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "rag_backend.agents.research_enrichment.is_safe_research_target",
        AsyncMock(return_value=True),
    )


async def _read(tool: _Tool, url: str = _PAGE) -> dict[str, str]:
    given = [{"title": "Agentes", "content": url, "source_type": "url"}]
    (source,) = await enrich_sources(
        given, ResearchEnrichmentParams(topic="agentes", research_tool=tool)
    )
    return source


def _given(*sources: dict[str, str], brief: str = "") -> EditorialWorkflowStartInput:
    return EditorialWorkflowStartInput(
        topic="Agentes", audience="Devs", brief=brief, sources=list(sources)
    )


# Scenario: The address of a page the owner gave is kept
# Scenario: A page says who published it, who wrote it and when
async def test_a_page_is_read_with_its_facts() -> None:
    details = PageDetails(publisher="Jornal", author="Ana Lima", published="2026-03-05")

    source = await _read(_Tool(details))

    assert source == {**_SOURCE, "source_type": "url"}


# Scenario: A fact the page does not give stays unknown
async def test_unknown_facts_are_not_kept() -> None:
    source = await _read(_Tool(PageDetails(publisher="Jornal")))

    assert source["publisher"] == "Jornal"
    assert not {"author", "published"} & set(source)


# Scenario: A page that cannot be read keeps only its address
async def test_a_refused_page_keeps_its_address() -> None:
    source = await _read(_Tool(UnsafeResearchTargetError("no")))

    assert source["url"] == _PAGE
    assert not {"publisher", "author", "published"} & set(source)


async def test_the_day_in_an_address_is_used() -> None:
    source = await _read(_Tool(PageDetails()), "https://example.com/2026/03/05/post")

    assert source["published"] == "2026-03-05"


async def test_the_tool_reads_the_page_through_the_checked_fetch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    html = '<meta property="og:site_name" content="Jornal">'
    fetch = AsyncMock(return_value=FetchedDocument(final_url=_PAGE, html=html))
    monkeypatch.setattr(research_tool, "fetch_public_document", fetch)

    details = await research_tool.PlaywrightResearchTool.page_details(_PAGE)

    assert details == PageDetails(publisher="Jornal")
    fetch.assert_awaited_once_with(_PAGE)


async def test_a_finding_shows_the_facts_of_its_page() -> None:
    reader = AsyncMock()
    reader.extract_key_points.return_value = {
        "key_points": ["Corta 40%"],
        "summary": "",
    }

    page, typed = await synthesize_research(reader, [_SOURCE, _TYPED])

    assert {key: page[key] for key in _FACTS} == _FACTS
    assert "url" not in typed


# Scenario: The caption and the blog give the whole address
def test_the_blog_reads_where_a_finding_is_from() -> None:
    finding = {"source": "Agentes", "summary": "Corta 40%.", **_FACTS}
    typed = {"source": "Nota", "summary": "Eu testei."}

    assert research_material({"research_findings": [finding, typed]}) == (
        f"Corta 40%. (Fonte: Jornal, Ana Lima, 05/03/2026, {_PAGE})",
        "Eu testei.",
    )


async def _slide(given: EditorialWorkflowStartInput, text: str) -> dict[str, object]:
    agent = MagicMock()
    agent.with_sources.return_value = agent
    agent.draft_slide = AsyncMock(return_value={"draft_text": text})
    params = SlideDraftGenerationParams(
        outline=[{"slide_index": 1, "title": "Agentes", "key_points": []}],
        book=source_book(given, None),
    )
    (draft,) = await generate_slide_drafts(cast(ContentDraftAgent, agent), params)
    return draft


# Scenario: Text the author wrote is never a source
async def test_a_slide_never_cites_the_typed_text() -> None:
    draft = await _slide(_given(_TYPED), _WRITTEN)

    assert draft["draft_text"] == "Corta 40%."


async def test_a_slide_names_the_page_as_it_is_known() -> None:
    draft = await _slide(_given(_SOURCE, _TYPED), "Corta 40%.\nFonte: Jornal, 2020")

    assert draft["draft_text"] == ("Corta 40%.\nFonte: Jornal, 05/03/2026, example.com")


# Scenario: The writer knows which pages it may name
def test_the_prompt_lists_the_pages() -> None:
    agent = ContentDraftAgent(MagicMock())

    scoped = agent.with_sources([f"Jornal, Ana Lima, 05/03/2026, {_PAGE}"])
    prompt = scoped._full_prompt("Escreva.", "Responda em JSON.")

    assert f"- Jornal, Ana Lima, 05/03/2026, {_PAGE}\n" in prompt
    assert prompt.endswith("Responda em JSON.")
    assert _PAGE not in agent._full_prompt("Escreva.", "Responda em JSON.")


def test_the_outline_knows_what_is_a_source() -> None:
    request = ModeOutlineRequest(workflow_input=_given(_SOURCE, _TYPED))

    page, typed = request.source_texts()

    assert page.startswith("[Source: Jornal")
    assert "not a source" in typed


def _brief(**fields: object) -> ContentModeBrief:
    policy = load_presentation_policy("hero_lower_third_v4")
    return replace(ContentModeBrief(content_mode="radar_ia", policy=policy), **fields)


# Scenario: A company's citations are left to its own contract
def test_a_company_has_no_book() -> None:
    company = _brief(scope=PromptScope(pack="business"))

    assert source_book(_given(_SOURCE), company) is None
    assert settle_sources({"body": _WRITTEN}, None) == {"body": _WRITTEN}
    assert with_written(None, []) is None


# Scenario: A mode that draws its source from the citation gets no second one
@pytest.mark.parametrize("mode", ["educational", "story", "curiosities"])
def test_an_added_mode_has_no_book(mode: str) -> None:
    brief = _brief(content_mode=mode, scope=PromptScope(mode=mode))
    assert source_book(_given(_SOURCE), brief) is None

    request = ModeOutlineRequest(_given(_SOURCE, _TYPED), brief)
    page, typed = request.source_texts()
    assert page.startswith("Origem: ")
    assert "[Source:" not in page
    assert typed == _TYPED["content"]


# Scenario: A mode that draws its source from the citation gets no second one
def test_an_older_mode_keeps_its_book() -> None:
    brief = _brief(content_mode="pov", scope=PromptScope(mode="pov"))
    assert source_book(_given(_SOURCE), brief) is not None


def test_the_pages_of_a_news_topic_may_be_named() -> None:
    quote = NewsQuote(
        quote_id="q1",
        url="https://x.com/ana/status/1",
        handle="ana",
        name="Ana Lima",
        excerpt="",
        lang_original="pt",
        text_pt="",
        text_en="",
    )
    news = _brief(quotes=(quote,), news_sources=("https://anthropic.com/news",))

    book = source_book(_given(), news)

    assert book is not None
    assert book.settle("Fonte: Ana Lima") == "Fonte: Ana Lima, @ana"
    assert book.settle("Fonte: Anthropic") == "Fonte: anthropic.com"


def test_a_source_the_person_asked_for_stays() -> None:
    asked = source_book(_given(brief="Cite a Folha."), None, ["Cite também o Estadão."])

    assert asked is not None
    assert settle_sources(
        {"points": [{"body": "Fonte: Folha"}, {"body": "Fonte: Estadão"}], "n": 1},
        asked,
    ) == {"points": [{"body": "Fonte: Folha"}, {"body": "Fonte: Estadão"}], "n": 1}


def test_the_translation_keeps_a_name_the_slide_kept() -> None:
    book = with_written(source_book(_given(), None), [{"body": "Fonte: Folha"}])

    assert settle_sources({"body": "Source: Folha"}, book) == {"body": "Source: Folha"}


# Scenario: Nothing is said about a date or an author nobody knows
def test_a_slide_and_a_caption_leave_the_remark_out() -> None:
    book = source_book(_given(_SOURCE), None)

    assert book is not None
    assert settle_sources({"body": "Droga Raia, sem data no material"}, book) == {
        "body": "Droga Raia"
    }
    assert book.settle("Droga Raia, no date in material", full=True) == "Droga Raia"


def test_the_plan_leaves_the_remark_out() -> None:
    planned = planned_without_unknown({
        "outline": [{"key_points": ["Droga Raia, sem data no material"], "n": 1}],
        "phase": "x, sem data",
    })

    assert planned == {
        "outline": [{"key_points": ["Droga Raia"], "n": 1}],
        "phase": "x, sem data",
    }
    assert planned_without_unknown({"phase": "x"}) == {"phase": "x"}


def test_the_blog_leaves_the_remark_out() -> None:
    def gated(*sections: DraftSection) -> GatedLanguage:
        voice = MagicMock(overall=80.0, breakdown={})
        findings = MagicMock(repeated_sentences=[], banned_phrases=[])
        return cast(
            "GatedLanguage",
            MagicMock(
                sections=sections, voice=voice, findings=findings, rewrite_passes=0
            ),
        )

    document = build_generated_document(
        GeneratedLanguages(
            pt=gated(DraftSection(heading=None, body_md="Jornal, sem data.")),
            en=gated(DraftSection(heading="Paper, undated", body_md="Oi")),
            title="T",
            en_title="T",
        ),
        "2026-01-01T00:00:00Z",
    )

    assert document.sections[0].body_md == "Jornal."
    assert document.translations["en"].sections[0].heading == "Paper"


def test_a_page_without_a_publisher_does_not_hide_the_site_name() -> None:
    other = {**_SOURCE, "url": f"{_PAGE}-2", "publisher": ""}
    book = source_book(_given(_SOURCE, other), None)

    assert book is not None
    assert "Jornal" in book.settle("Fonte: Jornal")
