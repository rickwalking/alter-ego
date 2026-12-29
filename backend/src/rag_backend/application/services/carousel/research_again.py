"""Another round of research when a person asks for it at the research review.

The researcher first reads what the person wrote: what to look for, which sources to take
out, or that it has to ask back. Only new pages are read; the summaries of the sources
that stay are kept.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.claims_policy import (
    start_claims_policy,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    load_content_mode_brief,
    prompts_of,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.research_sources import (
    Researcher,
    address_of,
    judged,
    new_pages,
    search,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_RESEARCH,
    REVIEW_ACTION_REVISE,
    SOURCE_TYPE_DOCUMENT,
    STRUCTURED_FEEDBACK_PASTED_TEXTS_KEY,
    STRUCTURED_FEEDBACK_REMOVED_SOURCES_KEY,
)
from rag_backend.domain.models.research_judgement import (
    ResearchToJudge,
    ResearchWish,
)
from rag_backend.domain.protocols import ResearchTool
from rag_backend.domain.round_answer import RoundAnswer, RoundOutcome, with_answer
from rag_backend.domain.source_reference import is_unread
from rag_backend.modules.business_profile import SEED_SOURCE_TYPE

_FINDINGS, _BRIEF, _SOURCES = "research_findings", "brief", "sources"
_REMOVED = "removed_sources"


def _texts_by_position(raw: object) -> dict[int, str]:
    """The pasted texts by the place of their link, counted from 1."""
    given = raw if isinstance(raw, list) else []
    return {
        each["position"]: each["text"]
        for each in given
        if isinstance(each, dict)
        and isinstance(each.get("position"), int)
        and isinstance(each.get("text"), str)
    }


@dataclass(frozen=True, kw_only=True)
class MoreResearch:
    """A review decision, and what is needed to research again.

    The route cleaned the feedback before it was queued. ``removed`` are the 1-based
    sources a person took out with a click, ``pasted`` the texts of links nobody read.
    """

    project_id: str
    action: str
    feedback: str | None = None
    removed: frozenset[int] = frozenset()
    pasted: Mapping[int, str] = field(default_factory=dict)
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
            pasted=_texts_by_position(
                structured.get(STRUCTURED_FEEDBACK_PASTED_TEXTS_KEY)
            ),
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


async def _found(
    researcher: Researcher, request: MoreResearch, step: tuple[_Known, ResearchWish]
) -> list[dict[str, str]]:
    """New pages about what the person asked for, from the sites the company allows."""
    known, wish = step
    if not wish.questions:
        return []
    policy = await start_claims_policy(request.db, request.project_id)
    pages = policy.with_own_sources(
        await search(researcher, request.research_tool, wish.questions)
    )
    seen = [*known.gone, *map(address_of, known.sources)]
    pages = new_pages(seen, pages)
    if not pages:
        return []
    fit = await judged(
        researcher,
        ResearchToJudge(
            topic=known.text("topic"),
            brief=known.text(_BRIEF),
            sources=pages,
            wish=request.feedback or "",
        ),
    )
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


async def _wish(
    researcher: Researcher, request: MoreResearch, known: _Known
) -> ResearchWish:
    """What to do: the sources a person clicked away, or what they wrote."""
    if request.removed:
        return ResearchWish(remove=frozenset(each - 1 for each in request.removed))
    return await researcher.read_research_wish(
        ResearchToJudge(
            topic=known.text("topic"),
            brief=known.text(_BRIEF),
            sources=known.sources,
            wish=(request.feedback or "").strip(),
        )
    )


async def _with_pasted(
    researcher: Researcher, prior: Mapping[str, object], request: MoreResearch
) -> dict[str, object]:
    """The research with pasted texts in the place of the links nobody could read."""
    known = _Known.of(prior)
    sources, findings = list(known.sources), list(known.findings)
    places = [
        at
        for at, source in enumerate(sources)
        if at + 1 in request.pasted and is_unread(source)
    ]
    if not places or len(findings) != len(sources):
        unchanged = RoundAnswer(outcome=RoundOutcome.UNCHANGED)
        return with_answer(prior, PHASE_RESEARCH, unchanged)
    for at in places:
        text = {"content": request.pasted[at + 1], "source_type": SOURCE_TYPE_DOCUMENT}
        sources[at] = {**sources[at], **text}
    mode = await load_content_mode_brief(request.db, request.project_id)
    fresh = await researcher.synthesize_research(
        [sources[at] for at in places], prompts_of(mode).notes.research
    )
    for at, finding in zip(places, fresh, strict=True):
        findings[at] = finding
    changed = RoundAnswer(outcome=RoundOutcome.CHANGED)
    return {
        **with_answer(prior, PHASE_RESEARCH, changed),
        _BRIEF: {**known.brief, _SOURCES: sources},
        _FINDINGS: findings,
    }


async def research_again(
    researcher: Researcher,
    prior: Mapping[str, object] | None,
    request: MoreResearch,
) -> None:
    """Do what the person asked of the research, and tell them what came of it."""
    if prior is None or not request.asked_at(prior):
        return
    if request.pasted:
        pasted = await _with_pasted(researcher, prior, request)
        await researcher.update_state(request.project_id, pasted)
        return
    seen = _Known.of(prior)
    wish = await _wish(researcher, request, seen)
    rest, removed = seen.without(wish.remove)
    added = await _found(researcher, request, (rest, wish))
    known = _Known(rest.brief, [*rest.sources, *added], rest.findings, rest.gone)
    answer = _answer(known, wish, (len(added), removed))
    updates = with_answer(prior, PHASE_RESEARCH, answer)
    if added or removed or wish.summarize_again:
        brief = {**known.brief, _SOURCES: known.sources}
        if known.gone:
            brief[_REMOVED] = known.gone
        updates[_BRIEF] = brief
        updates[_FINDINGS] = await _summed_up(researcher, request, (known, wish))
    await researcher.update_state(request.project_id, updates)


__all__ = ["MoreResearch", "research_again"]
