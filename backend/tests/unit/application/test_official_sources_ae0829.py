"""A company's research prefers the rule and neutral voices over other sellers.

Gherkin: tests/features/official_sources_ae0829.feature
"""

from __future__ import annotations

from collections.abc import Mapping
from unittest.mock import AsyncMock

import pytest

from rag_backend.agents import research_enrichment
from rag_backend.agents.research_enrichment import enrich_sources
from rag_backend.application.services.blog.blog_brief import research_material
from rag_backend.application.services.carousel import research_again as again
from rag_backend.application.services.carousel import research_sources as sources_of
from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.known_facts import known_pages
from rag_backend.application.services.carousel.outline_by_mode import with_origin
from rag_backend.application.services.carousel.research_again import (
    MoreResearch,
    research_again,
)
from rag_backend.application.services.carousel.research_sources import (
    FirstResearch,
    first_research,
)
from rag_backend.application.services.carousel.research_standing import business_of
from rag_backend.application.services.carousel.research_synthesis import (
    synthesize_research,
)
from rag_backend.domain.company_documents import document_source
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.constants.url_safety import RESEARCH_WHOLE_MAX_CHARS
from rag_backend.domain.models.research_judgement import (
    ResearchToJudge,
    ResearchWish,
    SourceFit,
)
from rag_backend.domain.protocols import ResearchEnrichmentParams
from rag_backend.domain.source_standing import (
    RIVAL_LABEL,
    RIVAL_LABEL_EN,
    RIVAL_ORIGIN,
    standing_of,
    without_rival_names,
)
from rag_backend.modules.business_profile import BusinessProfile, deployed_profile
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile

pytestmark = pytest.mark.unit

_TOPIC = "prazo de troca do produto"
_ARTICLE = "O prazo de troca do produto com defeito é de trinta dias."
_MENU = "Acesso rápido. Órgãos do governo. Legislação."
_RIVALS = ("loja-a", "loja-b", "loja-c")


def _company(speaker: str = "company") -> BusinessProfile:
    answers = StudioAnswers.model_validate({
        "name": "Loja Exemplo",
        "about": "Loja de roupas e presentes",
        "audience": "Clientes da loja",
        "speaker": speaker,
        "colors": {"main": "#4a1942", "accent": "#ff9f1c"},
    })
    return studio_profile("c-aaaaaaaaaaaa", answers)


class _Web:
    """Answers each search with the pages of these names."""

    def __init__(self, **answers: tuple[str, ...]) -> None:
        self.answers, self.searched = answers, list[str]()
        self.opened, self.closed = list[str](), False
        self.text = f"{_MENU}\n\n{_ARTICLE}"

    async def search_web(self, query: str, _types: object) -> list[dict[str, str]]:
        self.searched.append(query)
        return [
            {
                "url": f"https://{name}.example.com/",
                "title": name,
                "snippet": f"{name} fala do {_TOPIC}, e de {query}",
            }
            for name in self.answers.get(query.split()[0], ())
        ]

    async def scrape_url(self, url: str, most: int = 0) -> str:
        assert most == RESEARCH_WHOLE_MAX_CHARS
        self.opened.append(url)
        if self.closed:
            raise TimeoutError
        return self.text


class _Researcher:
    """Judges a page by its name: ``lei``, ``jornal``, ``loja`` or something else."""

    def __init__(self, *questions: str, is_ruled: bool = False) -> None:
        self.questions, self.is_ruled = questions, is_ruled
        self.judged = list[ResearchToJudge]()
        self.answers, self.update_state = True, AsyncMock()
        self.synthesize_research = AsyncMock(return_value=[])

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], params: ResearchEnrichmentParams
    ) -> list[dict[str, str]]:
        return await enrich_sources(sources, params)

    async def judge_sources(self, request: ResearchToJudge) -> SourceFit:
        self.judged.append(request)
        if not self.answers:
            raise TimeoutError

        def named(start: str) -> frozenset[int]:
            return frozenset(
                at
                for at, each in enumerate(request.sources)
                if each["title"].startswith(start)
            )

        return SourceFit(
            about=frozenset(range(len(request.sources))) - named("outro-assunto"),
            questions=self.questions,
            primary=named("lei"),
            neutral=named("jornal"),
            rivals=named("loja"),
            is_ruled=self.is_ruled,
        )

    async def read_research_wish(self, _request: ResearchToJudge) -> ResearchWish:
        return ResearchWish(questions=self.questions)

    async def settle_research(self, _request: object) -> None:
        raise TimeoutError


@pytest.fixture(autouse=True)
def _addresses_are_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        research_enrichment, "is_safe_research_target", AsyncMock(return_value=True)
    )


def _signed_by(monkeypatch: pytest.MonkeyPatch, profile: BusinessProfile) -> None:
    for module in (sources_of, again):
        monkeypatch.setattr(
            module,
            "start_claims_policy",
            AsyncMock(return_value=ClaimsPolicy(profile)),
        )


async def _first(researcher: _Researcher, web: _Web) -> list[dict[str, str]]:
    given = EditorialWorkflowStartInput(
        topic=_TOPIC,
        audience="a",
        brief="b",
        sources=[{"title": "minha nota", "content": "texto", "source_type": "text"}],
    )
    request = FirstResearch(project_id="p1", workflow_input=given, research_tool=web)
    note, *pages = (await first_research(researcher, request)).sources
    assert (note["title"], standing_of(note)) == ("minha nota", None)
    return pages


def _titles(sources: list[dict[str, str]]) -> list[str]:
    return [each["title"] for each in sources]


# Scenario: The judge knows what the company does
def test_only_a_company_that_speaks_as_one_has_a_business() -> None:
    business = business_of(ClaimsPolicy(_company()))
    assert business == "Loja Exemplo: Loja de roupas e presentes"
    assert business_of(ClaimsPolicy(_company("person"))) == ""
    assert business_of(ClaimsPolicy(deployed_profile())) == ""
    assert business_of(ClaimsPolicy()) == ""


# Scenario: The pages of one search are weighed against each other
async def test_a_public_body_comes_before_sellers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _signed_by(monkeypatch, _company())
    web = _Web(prazo=(*_RIVALS, "blog", "jornal", "lei", "outro-assunto"))
    researcher = _Researcher()
    found = await _first(researcher, web)
    assert _titles(found) == ["lei", "jornal", "blog"]
    assert [standing_of(each) for each in found] == ["primary", "neutral", "other"]
    assert researcher.judged[0].business == business_of(ClaimsPolicy(_company()))


# Scenario: Enough sound pages need no other search
# Scenario: The rule itself is missing
@pytest.mark.parametrize(
    ("first", "is_ruled", "searches"),
    [
        (("lei", "jornal-a", "jornal-b"), True, [_TOPIC]),
        (("jornal-a", "jornal-b", "jornal-c"), False, [_TOPIC]),
        (("jornal-a", "jornal-b", "jornal-c"), True, [_TOPIC, "lei"]),
        (("jornal-a", "jornal-b"), False, [_TOPIC, "lei", "outra"]),
    ],
)
async def test_what_is_still_searched(
    monkeypatch: pytest.MonkeyPatch,
    first: tuple[str, ...],
    searches: list[str],
    *,
    is_ruled: bool,
) -> None:
    _signed_by(monkeypatch, _company())
    web = _Web(prazo=first, lei=("lei-nova",))
    researcher = _Researcher("lei", "outra", is_ruled=is_ruled)
    found = await _first(researcher, web)
    assert web.searched == searches
    assert len(researcher.judged) == len(searches[:2])
    assert ("lei-nova" in _titles(found)) is (len(searches) > 1)


# Scenario: Too few sound pages
async def test_sellers_are_not_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    _signed_by(monkeypatch, _company())
    web = _Web(
        prazo=_RIVALS, lei=("lei", "loja-a", "outro-assunto"), jornal=("jornal",)
    )
    researcher = _Researcher("lei", "jornal")
    found = await _first(researcher, web)
    assert _titles(found) == ["lei", "jornal", "loja-a"]
    assert [len(each.sources) for each in researcher.judged] == [4, 3]


async def test_nothing_new_is_not_judged(monkeypatch: pytest.MonkeyPatch) -> None:
    _signed_by(monkeypatch, _company())
    researcher = _Researcher("nada")
    assert _titles(await _first(researcher, _Web(prazo=_RIVALS))) == list(_RIVALS)
    assert len(researcher.judged) == 1


# Scenario: The page of a public body is read
async def test_the_rule_is_read(monkeypatch: pytest.MonkeyPatch) -> None:
    _signed_by(monkeypatch, _company())
    web = _Web(prazo=("lei", "jornal"))
    rule, news = await _first(_Researcher(), web)
    assert web.opened == ["https://lei.example.com/", "https://jornal.example.com/"]
    assert rule["content"].startswith("lei fala do prazo")
    assert rule["content"].endswith(_ARTICLE)
    assert rule["source_type"] == news["source_type"] == "web_search"
    assert news["content"].endswith(_ARTICLE)


async def test_a_page_that_does_not_open_keeps_its_lines(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _signed_by(monkeypatch, _company())
    web = _Web(prazo=("lei",))
    web.closed = True
    [rule] = await _first(_Researcher(), web)
    assert rule["content"] == f"lei fala do {_TOPIC}, e de {_TOPIC}"
    assert rule["url"] == "https://lei.example.com/"


# Scenario: A law says it in other words than the topic
async def test_the_words_of_all_pages_find_the_part_of_a_law(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _signed_by(monkeypatch, _company())
    web = _Web(prazo=("lei", "jornal", "revista", "loja-caducidade"))
    others = [f"O prazo {n}. " + f"multa{n} " * 120 for n in range(8)]
    last = "O prazo de caducidade. " + "direito " * 120
    web.text = "\n\n".join([*others, last])
    rule, *rest = await _first(_Researcher(), web)
    assert "O prazo de caducidade." in rule["content"]
    assert "loja" not in str([rule, *rest])


# Scenario: The sources cannot be judged
async def test_without_a_judge_the_first_pages_stay(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _signed_by(monkeypatch, _company())
    researcher = _Researcher()
    researcher.answers = False
    web = _Web(prazo=(*_RIVALS, "jornal"))
    assert _titles(await _first(researcher, web)) == list(_RIVALS)


# Scenario: The personal studio stays as it is
@pytest.mark.parametrize("profile", [deployed_profile, lambda: _company("person")])
async def test_a_person_gets_the_first_pages(
    monkeypatch: pytest.MonkeyPatch, profile: object
) -> None:
    assert callable(profile)
    _signed_by(monkeypatch, profile())
    web = _Web(prazo=(*_RIVALS, "lei"))
    researcher = _Researcher("lei", is_ruled=True)
    found = await _first(researcher, web)
    assert _titles(found) == list(_RIVALS)
    assert [standing_of(each) for each in found] == [None] * 3
    assert (web.searched, web.opened) == ([_TOPIC], [])
    assert [each.business for each in researcher.judged] == [""]


async def _asked_again(
    monkeypatch: pytest.MonkeyPatch, researcher: _Researcher, web: _Web
) -> list[str]:
    _signed_by(monkeypatch, _company())
    document = document_source("Manual", ("A troca",))
    monkeypatch.setattr(again, "documents_about", AsyncMock(return_value=[document]))
    request = MoreResearch(
        project_id="p1",
        action=REVIEW_ACTION_REVISE,
        feedback="Quero a lei",
        research_tool=web,
    )
    prior = {"current_phase": PHASE_RESEARCH, "brief": {"topic": _TOPIC}}
    await research_again(researcher, prior, request)
    brief = researcher.update_state.await_args.args[1]["brief"]
    return _titles(brief["sources"])


# Scenario: A person asks for more sources
@pytest.mark.parametrize(
    ("pages", "kept"),
    [
        ((*_RIVALS, "lei", "jornal"), ["lei", "jornal"]),
        ((*_RIVALS, "loja-d"), list(_RIVALS)),
    ],
)
async def test_a_wish_adds_no_seller_beside_a_better_page(
    monkeypatch: pytest.MonkeyPatch, pages: tuple[str, ...], kept: list[str]
) -> None:
    titles = await _asked_again(monkeypatch, _Researcher("lei"), _Web(lei=pages))
    assert titles == [*kept, "Documento da empresa: Manual"]


async def test_a_wish_nobody_judged_keeps_the_first_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    researcher = _Researcher("lei")
    researcher.answers = False
    web = _Web(lei=(*_RIVALS, "lei"))
    titles = await _asked_again(monkeypatch, researcher, web)
    assert titles == [*_RIVALS, "Documento da empresa: Manual"]


_RIVAL = {
    "title": "Loja Concorrente",
    "content": "Troca em 7 dias.",
    "url": "https://concorrente.example.com/",
    "source_type": "web_search",
    "standing": "rival",
}
_LAW = {
    **_RIVAL,
    "title": "Lei",
    "url": "https://lei.example.com",
    "standing": "primary",
}


# Scenario: Only another seller has the fact
def test_a_slide_does_not_name_a_seller() -> None:
    def cites(source: str, label: str) -> dict[str, object]:
        return {"title": "t", "citation": {"source_id": source, "label": label}}

    slides = [
        cites("S1", "Lei, art. 1"),
        cites("S2", "Loja Concorrente"),
        {"title": "t"},
    ]
    law, rival, plain = without_rival_names(slides, [_LAW, _RIVAL])
    assert (law, plain) == (slides[0], slides[2])
    assert rival["citation"] == {
        "source_id": "S2",
        "label": RIVAL_LABEL,
        "label_en": RIVAL_LABEL_EN,
    }


async def test_the_writers_never_read_the_name_of_a_seller() -> None:
    origin = with_origin(_RIVAL)
    [page] = known_pages({"brief": {"sources": [_RIVAL]}})
    reader = AsyncMock()
    reader.extract_key_points.return_value = {"summary": "Troca.", "key_points": []}
    findings = await synthesize_research(reader, [_RIVAL])
    [text] = research_material({"research_findings": findings})
    for told in (origin, page.site, text):
        assert RIVAL_ORIGIN in told
        assert "oncorrente" not in told
    assert "Lei" in with_origin(_LAW)


@pytest.mark.parametrize("source", [{}, {"standing": "best"}, {"standing": None}])
def test_an_unknown_standing_is_none(source: Mapping[str, object]) -> None:
    assert standing_of(source) is None
