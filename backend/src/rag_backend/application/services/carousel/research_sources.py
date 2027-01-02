"""Finding pages for a carousel and keeping the ones about its topic.

The first research and every later round search the same way: the questions go to the web
one by one, the company's allowed sites hold, and the researcher reads what came back
before anybody sums it up. When the reading fails, the pages stay as the search gave them.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Protocol

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.claims_gate import citable_sources
from rag_backend.application.services.carousel.claims_policy import (
    ClaimsPolicy,
    start_claims_policy,
)
from rag_backend.application.services.carousel.company_knowledge import (
    documents_about,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.research_home import (
    home_first,
    home_of,
)
from rag_backend.application.services.carousel.research_reading import (
    MOST_OPENED,
    ToRead,
    read_pages,
    wanted_of,
)
from rag_backend.application.services.carousel.research_standing import (
    Choice,
    business_of,
    pages_about,
    questions_left,
)
from rag_backend.domain.company_documents import is_company_document
from rag_backend.domain.constants.carousel_workflow import PHASE_RESEARCH
from rag_backend.domain.constants.research_enrichment import (
    MAX_WEB_SEARCH_RESULTS,
    SEARCHED_PAGES,
    SOURCE_TYPE_WEB_SEARCH,
)
from rag_backend.domain.models.research_judgement import (
    ResearchToJudge,
    ResearchWish,
    SourceFit,
)
from rag_backend.domain.protocols import ResearchEnrichmentParams, ResearchTool
from rag_backend.domain.round_answer import RoundAnswer, RoundOutcome, with_answer
from rag_backend.modules.studio_companies import Wanted

logger = structlog.get_logger()

LOG_RESEARCH_NOT_JUDGED = "research_not_judged"


class Researcher(Protocol):
    """Reads the web, judges and sums up sources, and keeps the carousel's state."""

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], params: ResearchEnrichmentParams
    ) -> list[dict[str, str]]: ...

    async def judge_sources(self, request: ResearchToJudge) -> SourceFit: ...

    async def read_research_wish(self, request: ResearchToJudge) -> ResearchWish: ...

    async def synthesize_research(
        self, sources: list[dict[str, str]], note: str = ""
    ) -> list[dict[str, object]]: ...

    async def update_state(
        self, project_id: str, values: dict[str, object]
    ) -> None: ...


@dataclass(frozen=True, kw_only=True)
class FirstResearch:
    """What the research of a new carousel starts from."""

    project_id: str
    workflow_input: EditorialWorkflowStartInput
    db: AsyncSession | None = None
    research_tool: ResearchTool | None = None


@dataclass(frozen=True)
class Researched:
    """The sources to sum up, and what the carousel's state keeps besides them."""

    sources: list[dict[str, str]]
    state_fields: dict[str, object]

    def citable(self) -> list[dict[str, str]]:
        """The sources a slide of this carousel may cite."""
        return citable_sources(self.state_fields, self.sources)


def address_of(source: dict[str, str]) -> str:
    """What tells one source from another: its page, or its text without one."""
    return source.get("url") or source.get("content", "")


def new_pages(
    known: Sequence[str], found: Sequence[dict[str, str]]
) -> list[dict[str, str]]:
    """The pages of ``found`` at none of the ``known`` addresses, each once."""
    seen = set(known)
    added: list[dict[str, str]] = []
    for source in found:
        address = address_of(source)
        if address not in seen:
            seen.add(address)
            added.append(source)
    return added


async def search(
    researcher: Researcher, wanted: ResearchEnrichmentParams, questions: Sequence[str]
) -> list[dict[str, str]]:
    """The pages the web has for each question, searched as ``wanted`` says."""
    pages: list[dict[str, str]] = []
    for question in questions:
        params = replace(wanted, topic=question)
        pages.extend(await researcher.enrich_research_sources([], params))
    return pages


def how_to_search(tool: ResearchTool | None, business: str) -> ResearchEnrichmentParams:
    """A company's research looks at every page of a search and keeps the best ones.

    Who published a page is asked later, of the pages that stay.
    """
    if not business:
        return ResearchEnrichmentParams(topic="", research_tool=tool)
    return ResearchEnrichmentParams(
        topic="", research_tool=tool, most=SEARCHED_PAGES, details=False
    )


async def judged(researcher: Researcher, request: ResearchToJudge) -> SourceFit | None:
    """Which sources are about the topic; None when nobody could tell."""
    try:
        return await researcher.judge_sources(request)
    except Exception as exc:
        logger.warning(LOG_RESEARCH_NOT_JUDGED, error=type(exc).__name__)
        return None


def is_from_web(source: dict[str, str]) -> bool:
    """Whether a search found the page."""
    return source.get("source_type") == SOURCE_TYPE_WEB_SEARCH


def _was_looked_up(source: dict[str, str]) -> bool:
    """Whether a search found it, and not a person who gave it for this carousel."""
    return is_from_web(source) or is_company_document(source)


@dataclass(frozen=True)
class _Reading:
    """Sources and which of them are about the topic."""

    sources: list[dict[str, str]]
    fit: SourceFit

    def kept(self) -> list[dict[str, str]]:
        """Everything but the pages and the documents about something else."""
        return [
            source
            for position, source in enumerate(self.sources)
            if position in self.fit.about or not _was_looked_up(source)
        ]

    def pages(self) -> int:
        """How many web pages are about the topic."""
        return sum(1 for each in self.kept() if is_from_web(each))


async def _more(
    researcher: Researcher, request: FirstResearch, reading: _Reading
) -> list[dict[str, str]]:
    """Pages about the topic from the researcher's own questions."""
    policy = await start_claims_policy(request.db, request.project_id)
    how = how_to_search(request.research_tool, "")
    found = await search(researcher, how, reading.fit.questions)
    known = [address_of(source) for source in reading.sources]
    pages = [
        page
        for page in new_pages(known, policy.with_own_sources(found))
        if is_from_web(page)
    ]
    if not pages:
        return []
    given, home = request.workflow_input, home_of(policy)
    fit = await judged(
        researcher,
        ResearchToJudge(topic=given.topic, brief=given.brief, sources=pages, home=home),
    )
    about = fit.about if fit else frozenset()
    kept = [page for position, page in enumerate(pages) if position in about]
    return home_first(kept, home)[: MAX_WEB_SEARCH_RESULTS - reading.pages()]


async def _gathered(
    researcher: Researcher, request: FirstResearch, policy: ClaimsPolicy
) -> list[dict[str, str]]:
    given = request.workflow_input
    how = how_to_search(request.research_tool, business_of(policy))
    params = replace(how, topic=given.topic)
    read = await researcher.enrich_research_sources(
        policy.allowed(given.sources), params
    )
    documents = await documents_about(
        request.db, policy, Wanted(given.topic, given.brief)
    )
    return [*policy.with_own_sources(read), *documents]


async def _company_pages(
    researcher: Researcher,
    request: FirstResearch,
    seen: tuple[ResearchToJudge, SourceFit],
) -> list[dict[str, str]]:
    """The web pages a company's carousel rests on, the best ones read."""
    asked, fit = seen
    policy = await start_claims_policy(request.db, request.project_id)
    marked = pages_about(asked.sources, fit)
    pages = [page for page in marked if is_from_web(page)]
    if questions := questions_left(fit, pages):
        how = how_to_search(request.research_tool, asked.business)
        found = await search(researcher, how, questions)
        known = [address_of(source) for source in asked.sources]
        new = new_pages(known, policy.with_own_sources(found))
        new = [page for page in new if is_from_web(page)]
        more = await judged(researcher, replace(asked, sources=new)) if new else None
        pages += pages_about(new, more) if more else []
    to_read = ToRead(
        Choice(MOST_OPENED, asked.home).best(pages),
        wanted_of(asked.topic, asked.brief, pages),
        MAX_WEB_SEARCH_RESULTS,
    )
    return await read_pages(researcher, request.research_tool, to_read)


def first_pages(
    sources: list[dict[str, str]], most: int = MAX_WEB_SEARCH_RESULTS
) -> list[dict[str, str]]:
    """What a search nobody judged leaves: its first pages, as it ranked them."""
    web = [each for each in sources if is_from_web(each)][:most]
    return [each for each in sources if not is_from_web(each) or each in web]


async def first_research(researcher: Researcher, request: FirstResearch) -> Researched:
    """The sources of a new carousel, without what is about something else.

    When the search on the topic brings too few pages, the researcher asks the web in
    its own words. When nothing at all is about the topic, the answer says so.
    """
    policy = await start_claims_policy(request.db, request.project_id)
    sources = await _gathered(researcher, request, policy)
    given = request.workflow_input
    asked = ResearchToJudge(
        topic=given.topic,
        brief=given.brief,
        sources=sources,
        home=home_of(policy),
        business=business_of(policy),
    )
    tool = request.research_tool
    fit = await judged(researcher, asked) if tool is not None else None
    if fit is None:
        return Researched(first_pages(sources), policy.state_fields())
    reading = _Reading(sources, fit)
    kept, more = reading.kept(), list[dict[str, str]]()
    if asked.business:
        kept = [each for each in kept if not is_from_web(each)]
        more = await _company_pages(researcher, request, (asked, fit))
    elif reading.pages() < MAX_WEB_SEARCH_RESULTS:
        more = await _more(researcher, request, reading)
    fields = policy.state_fields()
    if not fit.about and not more:
        answer = RoundAnswer(outcome=RoundOutcome.OFF_TOPIC)
        fields.update(with_answer({}, PHASE_RESEARCH, answer))
    return Researched([*kept, *more], fields)


__all__ = [
    "FirstResearch",
    "Researched",
    "Researcher",
    "address_of",
    "first_pages",
    "first_research",
    "how_to_search",
    "is_from_web",
    "judged",
    "new_pages",
    "search",
]
