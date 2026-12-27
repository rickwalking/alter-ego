"""Research again when a person asks for more at the research review."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.claims_policy import (
    start_claims_policy,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    load_content_mode_brief,
    prompts_of,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
)
from rag_backend.domain.protocols import ResearchEnrichmentParams, ResearchTool


class Researcher(Protocol):
    """Reads the web, sums up sources and keeps the carousel's state."""

    async def enrich_research_sources(
        self, sources: list[dict[str, str]], params: ResearchEnrichmentParams
    ) -> list[dict[str, str]]: ...

    async def synthesize_research(
        self, sources: list[dict[str, str]], note: str = ""
    ) -> list[dict[str, object]]: ...

    async def update_state(
        self, project_id: str, values: dict[str, object]
    ) -> None: ...


@dataclass(frozen=True)
class MoreResearch:
    """A review decision, and what is needed to research again.

    The route cleaned the feedback before it was queued.
    """

    project_id: str
    action: str
    feedback: str | None
    db: AsyncSession | None
    research_tool: ResearchTool | None

    def asked_at(self, prior: CarouselWorkflowState | None) -> bool:
        """Whether the decision asks for more at the research review."""
        phase = str((prior or {}).get("current_phase", ""))
        return self.action == REVIEW_ACTION_REVISE and phase == PHASE_RESEARCH


def _added(
    known: Sequence[dict[str, str]], found: Sequence[dict[str, str]]
) -> list[dict[str, str]]:
    """The pages of ``found`` that no source of ``known`` has, each once."""
    seen = {source.get("url") or source.get("content", "") for source in known}
    added: list[dict[str, str]] = []
    for source in found:
        address = source.get("url") or source.get("content", "")
        if address not in seen:
            seen.add(address)
            added.append(source)
    return added


async def _found(
    researcher: Researcher,
    request: MoreResearch,
    questions: Sequence[str],
) -> list[dict[str, str]]:
    """The pages the web has for each question, from the sites the company allows."""
    pages: list[dict[str, str]] = []
    for question in questions:
        params = ResearchEnrichmentParams(
            topic=question, research_tool=request.research_tool
        )
        pages.extend(await researcher.enrich_research_sources([], params))
    policy = await start_claims_policy(request.db, request.project_id)
    return policy.with_own_sources(pages)


async def research_again(
    researcher: Researcher,
    prior: CarouselWorkflowState | None,
    request: MoreResearch,
) -> None:
    """Add the pages a new search finds, and sum up all the sources again.

    The topic is searched, and what the person asked for. The findings and the sources
    stay as they are when the search finds nothing new.
    """
    if prior is None or not request.asked_at(prior):
        return
    brief = dict(prior.get("brief") or {})
    kept = brief.get("sources")
    known = list(kept) if isinstance(kept, list) else []
    wish = (request.feedback or "").strip()
    questions = [text for text in (str(brief.get("topic", "")), wish) if text]
    added = _added(known, await _found(researcher, request, questions))
    if not added:
        return
    mode = await load_content_mode_brief(request.db, request.project_id)
    note = "\n".join(text for text in (prompts_of(mode).notes.research, wish) if text)
    sources = [*known, *added]
    findings = await researcher.synthesize_research(sources, note)
    await researcher.update_state(
        request.project_id,
        {"research_findings": findings, "brief": {**brief, "sources": sources}},
    )


__all__ = ["MoreResearch", "Researcher", "research_again"]
