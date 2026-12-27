"""Asking for more at the research review searches again.

Gherkin: tests/features/research_again_ae0733.feature
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from langgraph.checkpoint.memory import MemorySaver

from rag_backend.application.services.carousel import research_again as subject
from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowConfig,
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.research_again import (
    MoreResearch,
    research_again,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_OUTLINE,
    PHASE_RESEARCH,
    PHASE_STATUS_AWAITING_HUMAN,
    REVIEW_ACTION_APPROVE,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.models import ResearchSourceType
from rag_backend.domain.models.research_judgement import ResearchWish, SourceFit

pytestmark = [
    pytest.mark.unit,
    pytest.mark.asyncio,
    pytest.mark.usefixtures("own_carousel"),
]

_TOPIC = "Pilotos de inteligência artificial nas empresas"
_WISH = "Busque o estudo sobre pilotos de inteligência artificial"
_QUESTION = "estudo pilotos inteligência artificial"
_KNOWN = {"title": "Um", "content": "Texto um", "url": "https://a.com/1"}


class _Web:
    """The web: each question gives its pages."""

    def __init__(self, pages: dict[str, list[str]]) -> None:
        self._pages = pages
        self.asked: list[str] = []

    async def scrape_url(self, url: str) -> str:
        return url

    async def search_web(
        self, query: str, _source_types: list[ResearchSourceType]
    ) -> list[dict[str, str]]:
        self.asked.append(query)
        return [
            {
                "url": url,
                "title": "Pilotos de inteligência artificial",
                "snippet": f"O que o estudo diz sobre os pilotos em {url}",
            }
            for url in self._pages.get(query, [])
        ]


def _service(web: _Web) -> EditorialWorkflowService:
    """A service whose engine is real and whose summary counts the sources."""
    service = EditorialWorkflowService(
        EditorialWorkflowConfig(
            llm=MagicMock(), research_tool=web, checkpointer=MemorySaver()
        )
    )

    async def summed(
        sources: list[dict[str, str]], note: str = ""
    ) -> list[dict[str, object]]:
        return [{"finding": source["url"], "note": note} for source in sources]

    engine = service._orchestrator
    engine.synthesize_research = AsyncMock(side_effect=summed)
    engine.read_research_wish = AsyncMock(
        return_value=ResearchWish(questions=(_QUESTION,))
    )
    engine.judge_sources = AsyncMock(return_value=SourceFit(frozenset(range(9))))
    return service


async def _waiting(web: _Web) -> EditorialWorkflowService:
    service = _service(web)
    await service._orchestrator.start(
        "p1",
        {"topic": _TOPIC, "sources": [_KNOWN]},
        research_findings=[{"finding": "old"}],
    )
    return service


async def _review(service: EditorialWorkflowService, action: str) -> None:
    await service.resume_workflow(
        ResumeWorkflowInput(
            project_id="p1", action=action, reviewer_id="r1", feedback=_WISH
        )
    )


async def test_new_pages_join_the_sources() -> None:
    # Scenario: A revision of the research adds the pages found
    web = _Web({_QUESTION: ["https://a.com/1", "https://b.com/2"]})
    service = await _waiting(web)

    await _review(service, REVIEW_ACTION_REVISE)

    state = await service._orchestrator.get_state("p1")
    assert state is not None
    addresses = ["https://a.com/1", "https://b.com/2"]
    assert web.asked == [_QUESTION]
    assert [source["url"] for source in state["brief"]["sources"]] == addresses
    assert [f["finding"] for f in state["research_findings"]] == ["old", addresses[1]]
    assert state["current_phase"] == PHASE_RESEARCH
    assert state["phase_status"] == PHASE_STATUS_AWAITING_HUMAN


async def test_a_known_page_changes_nothing() -> None:
    # Scenario: A page that is already a source is not added twice
    service = await _waiting(_Web({_QUESTION: ["https://a.com/1"]}))

    await _review(service, REVIEW_ACTION_REVISE)

    state = await service._orchestrator.get_state("p1")
    assert state is not None
    assert state["brief"]["sources"] == [_KNOWN]
    assert state["research_findings"] == [{"finding": "old"}]
    service._orchestrator.synthesize_research.assert_not_awaited()


@pytest.mark.parametrize(
    ("action", "phase"),
    [
        (REVIEW_ACTION_APPROVE, PHASE_RESEARCH),
        (REVIEW_ACTION_REVISE, PHASE_OUTLINE),
    ],
)
async def test_nothing_else_searches(action: str, phase: str) -> None:
    # Scenario: Only a revision of the research searches
    web = _Web({_QUESTION: ["https://b.com/2"]})
    request = MoreResearch(
        project_id="p1", action=action, feedback=_WISH, research_tool=web
    )
    orchestrator = _service(web)._orchestrator

    await research_again(
        orchestrator, {"current_phase": phase, "brief": {"topic": _TOPIC}}, request
    )
    await research_again(orchestrator, None, request)

    assert web.asked == []


async def test_the_company_sites_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    # Scenario: A company's allowed sites hold for the new search
    policy = MagicMock(spec=ClaimsPolicy)
    policy.with_own_sources.return_value = []
    monkeypatch.setattr(subject, "start_claims_policy", AsyncMock(return_value=policy))
    service = await _waiting(_Web({_QUESTION: ["https://b.com/2"]}))

    await _review(service, REVIEW_ACTION_REVISE)

    read = policy.with_own_sources.call_args.args[0]
    assert [page["url"] for page in read] == ["https://b.com/2"]
    state = await service._orchestrator.get_state("p1")
    assert state is not None
    assert state["brief"]["sources"] == [_KNOWN]
