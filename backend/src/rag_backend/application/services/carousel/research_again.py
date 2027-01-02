"""Another round of research when a person asks for it at the research review.

The researcher first reads what the person wrote: what to look for, which sources to take
out, or that it has to ask back. Only new pages are read; the summaries of the sources
that stay are kept.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.claims_policy import (
    start_claims_policy,
)
from rag_backend.application.services.carousel.company_knowledge import (
    documents_about,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    load_content_mode_brief,
    prompts_of,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.research_corrections import (
    Settler,
    facts_of,
    pages_of,
    settled,
)
from rag_backend.application.services.carousel.research_home import home_of
from rag_backend.application.services.carousel.research_reading import (
    MOST_OPENED,
    ToRead,
    read_pages,
    wanted_of,
)
from rag_backend.application.services.carousel.research_sources import (
    Researcher,
    address_of,
    first_pages,
    how_to_search,
    is_from_web,
    judged,
    new_pages,
    search,
)
from rag_backend.application.services.carousel.research_standing import (
    Choice,
    business_of,
    pages_about,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
    STRUCTURED_FEEDBACK_REMOVED_SOURCES_KEY,
)
from rag_backend.domain.constants.research_enrichment import MAX_WEB_SEARCH_RESULTS
from rag_backend.domain.models.research_judgement import (
    ResearchToJudge,
    ResearchToSettle,
    ResearchWish,
    SettledResearch,
    WishMet,
)
from rag_backend.domain.protocols import ResearchTool
from rag_backend.domain.research_corrections import CORRECTIONS_KEY, corrections_in
from rag_backend.domain.round_answer import RoundAnswer, RoundOutcome, with_answer
from rag_backend.modules.business_profile import SEED_SOURCE_TYPE
from rag_backend.modules.studio_companies import Wanted

_FINDINGS, _BRIEF, _SOURCES = "research_findings", "brief", "sources"
_REMOVED = "removed_sources"


class ResearcherOfRounds(Researcher, Settler, Protocol):
    """Researches again, and reads the result once more."""


@dataclass(frozen=True, kw_only=True)
class MoreResearch:
    """A review decision, and what is needed to research again.

    The route cleaned the feedback before it was queued. ``removed`` are the 1-based
    sources a person took out with a click.
    """

    project_id: str
    action: str
    feedback: str | None = None
    removed: frozenset[int] = frozenset()
    db: AsyncSession | None = None
    research_tool: ResearchTool | None = None

    @classmethod
    def decided(
        cls, params: ResumeWorkflowInput, tool: ResearchTool | None
    ) -> MoreResearch:
        """The request in a review decision."""
        structured = params.structured_feedback or {}
        raw = structured.get(STRUCTURED_FEEDBACK_REMOVED_SOURCES_KEY)
        return cls(
            project_id=params.project_id,
            action=params.action,
            feedback=params.feedback,
            removed=frozenset(raw) if isinstance(raw, list) else frozenset(),
            db=params.db,
            research_tool=tool,
        )

    def asked_at(self, prior: Mapping[str, object] | None) -> bool:
        """Whether the decision asks for more at the research review."""
        phase = str((prior or {}).get("current_phase", ""))
        return self.action == REVIEW_ACTION_REVISE and phase == PHASE_RESEARCH


@dataclass(frozen=True)
class _Known:
    """The sources a person saw, each with its summary."""

    brief: dict[str, object]
    sources: list[dict[str, str]]
    findings: list[dict[str, object]]
    gone: list[str] = field(default_factory=list)

    @classmethod
    def of(cls, prior: Mapping[str, object]) -> _Known:
        raw = prior.get(_BRIEF)
        brief = dict(raw) if isinstance(raw, dict) else {}
        findings = prior.get(_FINDINGS)
        gone = brief.get(_REMOVED)
        kept = brief.get(_SOURCES)
        return cls(
            brief=brief,
            sources=list(kept) if isinstance(kept, list) else [],
            findings=list(findings) if isinstance(findings, list) else [],
            gone=list(gone) if isinstance(gone, list) else [],
        )

    def text(self, name: str) -> str:
        return str(self.brief.get(name) or "")

    def without(self, positions: frozenset[int]) -> tuple[_Known, int]:
        """The rest after taking sources out; the studio's own ones always stay."""
        out = {
            position
            for position in positions
            if position < len(self.sources)
            and self.sources[position].get("source_type") != SEED_SOURCE_TYPE
        }
        matched = len(self.findings) == len(self.sources)
        rest = _Known(
            brief=self.brief,
            sources=[s for i, s in enumerate(self.sources) if i not in out],
            findings=[
                each
                for i, each in enumerate(self.findings)
                if not (matched and i in out)
            ],
            gone=[*self.gone, *(address_of(self.sources[i]) for i in sorted(out))],
        )
        return rest, len(out)


async def _company_found(
    researcher: Researcher, request: MoreResearch, seen: tuple[ResearchToJudge, int]
) -> list[dict[str, str]]:
    """The documents about the questions and the best pages, no rival beside another."""
    asked, most = seen
    fit = await judged(researcher, asked)
    if fit is None:
        return first_pages(asked.sources, most)
    pages = [each for each in pages_about(asked.sources, fit) if is_from_web(each)]
    choice = Choice(max(most, MOST_OPENED), asked.home)
    wanted = wanted_of(asked.topic, asked.wish, pages)
    to_read = ToRead(choice.better_than_rivals(pages), wanted, most)
    read = await read_pages(researcher, request.research_tool, to_read)
    given = enumerate(asked.sources)
    return [*read, *(s for at, s in given if at in fit.about and not is_from_web(s))]


async def _found(
    researcher: Researcher, request: MoreResearch, step: tuple[_Known, ResearchWish]
) -> list[dict[str, str]]:
    """What is new about the person's questions.

    Pages come from the sites the company allows, and passages from its own documents.
    """
    known, wish = step
    if not wish.questions:
        return []
    policy = await start_claims_policy(request.db, request.project_id)
    how = how_to_search(request.research_tool, business_of(policy))
    pages = policy.with_own_sources(await search(researcher, how, wish.questions))
    seen = [*known.gone, *map(address_of, known.sources)]
    documents = await documents_about(
        request.db,
        policy,
        Wanted("\n".join(wish.questions), known=tuple(seen)),
    )
    pages = [*new_pages(seen, pages), *documents]
    if not pages:
        return []
    asked = ResearchToJudge(
        topic=known.text("topic"),
        brief=known.text(_BRIEF),
        sources=pages,
        wish=request.feedback or "",
        home=home_of(policy),
        business=business_of(policy),
    )
    if asked.business:
        most = MAX_WEB_SEARCH_RESULTS * len(wish.questions)
        return await _company_found(researcher, request, (asked, most))
    fit = await judged(researcher, asked)
    if fit is None:
        return pages
    return [page for position, page in enumerate(pages) if position in fit.about]


async def _summed_up(
    researcher: Researcher, request: MoreResearch, step: tuple[_Known, ResearchWish]
) -> list[dict[str, object]]:
    """The summaries of ``step``'s sources: all of them when told in another way."""
    known, wish = step
    mode = await load_content_mode_brief(request.db, request.project_id)
    note = prompts_of(mode).notes.research
    if wish.summarize_again or len(known.findings) > len(known.sources):
        told = "\n".join(text for text in (note, request.feedback) if text)
        return await researcher.synthesize_research(known.sources, told)
    fresh = known.sources[len(known.findings) :]
    if not fresh:
        return known.findings
    return [*known.findings, *await researcher.synthesize_research(fresh, note)]


def _answer(known: _Known, wish: ResearchWish, counts: tuple[int, int]) -> RoundAnswer:
    added, removed = counts
    done = bool(added or removed or wish.summarize_again)
    if not done and wish.said and not wish.questions:
        outcome = RoundOutcome.QUESTION
    elif not known.sources:
        outcome = RoundOutcome.OFF_TOPIC
    elif not done:
        outcome = RoundOutcome.UNCHANGED
    elif wish.questions and not added:
        outcome = RoundOutcome.PARTLY
    else:
        outcome = RoundOutcome.CHANGED
    said = wish.said if outcome is RoundOutcome.QUESTION else ""
    return RoundAnswer(outcome=outcome, said=said, added=added, removed=removed)


def _settled_answer(first: RoundAnswer, last: SettledResearch) -> RoundAnswer:
    """``first``, which counts the sources, made true to what is there now."""
    if first.outcome is RoundOutcome.OFF_TOPIC:
        return first
    if first.outcome in {RoundOutcome.UNCHANGED, RoundOutcome.QUESTION}:
        return replace(first, said=first.said or last.said)
    full = last.met is WishMet.ALL
    outcome = RoundOutcome.CHANGED if full else RoundOutcome.PARTLY
    return replace(first, outcome=outcome, said=last.said)


async def _last_reading(
    researcher: Settler, request: MoreResearch, known: _Known
) -> SettledResearch | None:
    """The research read once more against what the person wrote.

    A source clicked away says nothing that the texts would have to respect.
    """
    wish = (request.feedback or "").strip()
    if request.removed or not wish:
        return None
    return await settled(
        researcher,
        ResearchToSettle(
            topic=known.text("topic"),
            brief=known.text(_BRIEF),
            facts=facts_of(known.sources, known.findings),
            pages=pages_of(known.sources),
            wish=wish,
            earlier=corrections_in(known.brief),
        ),
    )


async def _wish(
    researcher: Researcher, request: MoreResearch, known: _Known
) -> ResearchWish:
    """What to do: the sources a person clicked away, or what they wrote."""
    if request.removed:
        return ResearchWish(remove=frozenset(each - 1 for each in request.removed))
    policy = await start_claims_policy(request.db, request.project_id)
    return await researcher.read_research_wish(
        ResearchToJudge(
            topic=known.text("topic"),
            brief=known.text(_BRIEF),
            sources=known.sources,
            wish=(request.feedback or "").strip(),
            home=home_of(policy),
        )
    )


async def research_again(
    researcher: ResearcherOfRounds,
    prior: Mapping[str, object] | None,
    request: MoreResearch,
) -> None:
    """Do what the person asked of the research, and tell them what came of it."""
    if prior is None or not request.asked_at(prior):
        return
    seen = _Known.of(prior)
    wish = await _wish(researcher, request, seen)
    rest, removed = seen.without(wish.remove)
    added = await _found(researcher, request, (rest, wish))
    known = _Known(rest.brief, [*rest.sources, *added], rest.findings, rest.gone)
    answer = _answer(known, wish, (len(added), removed))
    brief, updates = dict(known.brief), dict[str, object]()
    findings = known.findings
    if added or removed or wish.summarize_again:
        brief[_SOURCES] = known.sources
        if known.gone:
            brief[_REMOVED] = known.gone
        findings = await _summed_up(researcher, request, (known, wish))
        updates = {_BRIEF: brief, _FINDINGS: findings}
    last = await _last_reading(researcher, request, replace(known, findings=findings))
    if last is not None:
        if last.corrections != corrections_in(brief):
            updates[_BRIEF] = {**brief, CORRECTIONS_KEY: list(last.corrections)}
            if answer.outcome is not RoundOutcome.OFF_TOPIC:
                answer = replace(answer, outcome=RoundOutcome.CHANGED)
        answer = _settled_answer(answer, last)
    updates.update(with_answer(prior, PHASE_RESEARCH, answer))
    await researcher.update_state(request.project_id, updates)


__all__ = ["MoreResearch", "research_again"]
