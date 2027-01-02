"""The slide plan of a carousel: a new one, or the seen one changed after feedback.

A plan that was not approved is dropped from the state, so the step runs again. When the
person said what is wrong, the plan they saw waits in ``outline_in_revision`` and only
what they asked for changes. Every note of the step stays in force: the newest is the
wish, the ones before it are told along.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.claims_gate import (
    checks_claims,
    without_refused_labels,
)
from rag_backend.application.services.carousel.content_feedback_lifecycle import (
    active_feedback_notes,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
    prompts_of,
)
from rag_backend.application.services.carousel.editorial_distribution_pack import (
    load_carousel_project,
)
from rag_backend.application.services.carousel.editorial_workflow_generators import (
    generate_outline,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.named_slides import read_named_slides
from rag_backend.application.services.carousel.outline_by_mode import (
    HookSelection,
    ModeOutlineRequest,
    OutlineAgent,
    attach_hook_and_checks,
    known_sources,
)
from rag_backend.application.services.carousel.outline_normalize import (
    OUTLINE_FIELD_TITLE,
    normalize_editorial_outline,
)
from rag_backend.application.services.carousel.presentation_policy import (
    render_presentation_policy_context,
)
from rag_backend.application.services.carousel.recent_hooks import load_recent_hooks
from rag_backend.application.services.carousel.types import LEGACY_SLIDE_COUNT
from rag_backend.domain.company_documents import with_document_names
from rag_backend.domain.constants.carousel_workflow import PHASE_OUTLINE
from rag_backend.domain.constants.pov_prompts import OUTLINE_FIELD_HOOK_CANDIDATES
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_OUTLINE,
    STATE_FIELD_OUTLINE_IN_REVISION,
    STATE_FIELD_PROJECT_ID,
)
from rag_backend.domain.models.outline_revision import (
    OutlineRevision,
    OutlineRevisionRequest,
)
from rag_backend.domain.protocols.recent_hooks import RecentHookReader
from rag_backend.domain.round_answer import (
    RoundAnswer,
    RoundOutcome,
    notes_answered,
    with_answer,
)
from rag_backend.domain.run_work import WORK_PLANNING, RunWork, tell_work
from rag_backend.domain.source_standing import without_rival_names

_REST_STAYS = re.compile(
    r"\b(?:n[ãa]o\s+(?:mex|mud|alter|toqu|troqu)\w*|mantenha|manter|mant[ée]m|deix[ae]\w*"
    r"|don['\u2019]t\s+(?:touch|change)|do\s+not\s+(?:touch|change)|keep|leave)"
    r"\s+(?:\w+\s+){0,3}?(?:rest\w*|demais|outr[oa]s|others?)\b",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True, kw_only=True)
class OutlineStep:
    """What planning a carousel needs: the planner, the brief and the project."""

    agent: OutlineAgent
    workflow_input: EditorialWorkflowStartInput
    brief: ContentModeBrief | None = None
    db: AsyncSession | None = None
    recent_hooks: RecentHookReader | None = None


def slides_allowed(wish: str, count: int) -> frozenset[int]:
    """The slides a round may change.

    One the person wants left alone is never changed, and "leave the rest" leaves only
    the ones they named. Otherwise a correction may reach every slide it is true for.
    """
    named = read_named_slides([wish])
    every = frozenset(range(1, count + 1))
    if named.wanted and _REST_STAYS.search(wish):
        return every & named.wanted
    return every - named.kept


def _in_revision(state: Mapping[str, object], expected: int) -> list[dict[str, object]]:
    """The plan the person asked to change; empty when a new one has to be made."""
    raw = state.get(STATE_FIELD_OUTLINE_IN_REVISION)
    slides = [each for each in raw if isinstance(each, dict)] if raw else []
    return slides if len(slides) == expected else []


def _request(
    step: OutlineStep, state: Mapping[str, object], slides: list[dict[str, object]]
) -> OutlineRevisionRequest:
    notes = active_feedback_notes(state, PHASE_OUTLINE)
    given, brief = step.workflow_input, step.brief
    mode = ModeOutlineRequest(
        workflow_input=given, brief=brief, checks_claims=checks_claims(state)
    )
    roles = brief.policy.slides if brief is not None and brief.has_roles else ()
    return OutlineRevisionRequest(
        topic=given.topic,
        audience=given.audience,
        brief=given.brief,
        slides=slides,
        wish=notes[-1],
        earlier=tuple(notes[:-1]),
        sources=mode.source_texts(),
        roles=tuple(slide.role or "" for slide in roles),
        known_sources=known_sources(mode),
        checked_sources=tuple(mode.citable_texts()) if mode.checks_claims else (),
        policy_context=(
            render_presentation_policy_context(brief.policy) if brief else ""
        ),
        thesis=brief.thesis if brief else "",
        goal=brief.cta_sentence if brief else "",
        persona=given.persona if brief is not None and brief.is_pov else None,
        prompts=prompts_of(brief),
    )


def _kept_as_asked(
    request: OutlineRevisionRequest, revision: OutlineRevision
) -> OutlineRevision:
    """The revision without changes on slides the person wanted left alone."""
    allowed = slides_allowed(request.wish, len(request.slides))
    changed = tuple(each for each in revision.changed if each in allowed)
    slides = [
        revision.slides[position - 1] if position in changed else slide
        for position, slide in enumerate(request.slides, 1)
    ]
    return replace(revision, slides=slides, changed=changed)


def _stayed(
    request: OutlineRevisionRequest, revision: OutlineRevision
) -> tuple[int, ...]:
    """The slides the wish names to be changed and that did not change."""
    if not revision.changed:
        return ()
    every = range(1, len(request.slides) + 1)
    named = read_named_slides([request.wish]).wanted.intersection(every)
    return tuple(sorted(named.difference(revision.changed)))


def _outcome(revision: OutlineRevision, undone: tuple[int, ...]) -> RoundOutcome:
    """What came of it; ``undone`` are named slides without a change. Words without a change or a refusal ask the person back."""
    if not revision.changed:
        asks = bool(revision.said) and not revision.refused
        return RoundOutcome.QUESTION if asks else RoundOutcome.UNCHANGED
    partly = revision.refused or bool(undone)
    return RoundOutcome.PARTLY if partly else RoundOutcome.CHANGED


def _new_opening(
    step: OutlineStep, before: dict[str, object], outline: list[dict[str, object]]
) -> list[dict[str, object]]:
    """The plan with its new first title among the openings the person can pick."""
    brief = step.brief
    if brief is None or not brief.has_roles:
        return outline
    title = str(outline[0].get(OUTLINE_FIELD_TITLE, ""))
    raw = before.get(OUTLINE_FIELD_HOOK_CANDIDATES)
    others = [str(each) for each in raw] if isinstance(raw, list) else []
    old = before.get(OUTLINE_FIELD_TITLE)
    kept = [each for each in others if each not in {title, old}]
    return attach_hook_and_checks(
        outline, replace(brief, hook_text=title), HookSelection([title, *kept])
    )


async def _forget_picked_opening(step: OutlineStep, project_id: str) -> None:
    """Drop the opening picked before the person asked for another one.

    A picked opening is written over slide 1 at every later step.
    """
    if step.db is None or step.brief is None or not step.brief.hook_text:
        return
    project = await load_carousel_project(step.db, project_id)
    if project is not None:
        project.hook_text = None
        await step.db.flush()


async def _revised(
    step: OutlineStep, state: Mapping[str, object], slides: list[dict[str, object]]
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """The changed plan, and what the planner answers about it."""
    await tell_work(RunWork(WORK_PLANNING))
    request = _request(step, state, slides)
    revision = _kept_as_asked(request, await step.agent.revise_outline(request))
    cleaned = without_refused_labels(
        state, normalize_editorial_outline(revision.slides)
    )
    outline = [
        cleaned[position - 1] if position in revision.changed else slide
        for position, slide in enumerate(slides, 1)
    ]
    first, now = slides[0], outline[0]
    if first.get(OUTLINE_FIELD_TITLE) != now.get(OUTLINE_FIELD_TITLE):
        outline = _new_opening(step, first, outline)
        await _forget_picked_opening(step, str(state.get(STATE_FIELD_PROJECT_ID, "")))
    stayed = _stayed(request, revision)
    unknown = read_named_slides([request.wish]).missing(range(1, len(slides) + 1))
    answer = RoundAnswer(
        outcome=_outcome(revision, stayed + unknown),
        said=revision.said,
        slides=revision.changed,
        stayed=stayed,
        unknown=unknown,
        notes=len(active_feedback_notes(state, PHASE_OUTLINE)),
    )
    return outline, with_answer(state, PHASE_OUTLINE, answer)


async def _planned(
    step: OutlineStep, state: Mapping[str, object]
) -> list[dict[str, object]]:
    """A new plan, with the owner's recent openings for hook diversity."""
    brief = step.brief
    if brief is None or not brief.is_pov:
        request = ModeOutlineRequest(
            workflow_input=step.workflow_input,
            brief=brief,
            checks_claims=checks_claims(state),
        )
        outline = await generate_outline(step.agent, request)
        return without_refused_labels(state, outline)
    recent = await load_recent_hooks(
        step.recent_hooks, str(state.get(STATE_FIELD_PROJECT_ID, ""))
    )
    return await generate_outline(
        step.agent,
        ModeOutlineRequest(
            workflow_input=step.workflow_input,
            brief=brief,
            recent_hooks=recent.headings,
            hook_seed=recent.total,
        ),
    )


async def plan_outline(
    step: OutlineStep, state: Mapping[str, object]
) -> dict[str, object]:
    """The plan to review, and what the planner tells the person about it."""
    brief = step.brief
    expected = brief.policy.slide_count if brief else LEGACY_SLIDE_COUNT
    slides = _in_revision(state, expected)
    notes = len(active_feedback_notes(state, PHASE_OUTLINE))
    if slides and notes > notes_answered(state, PHASE_OUTLINE):
        planned, updates = await _revised(step, state, slides)
    else:
        planned, updates = await _planned(step, state), {}
    sources = step.workflow_input.sources
    updates[STATE_FIELD_OUTLINE] = without_rival_names(
        with_document_names(planned, sources), sources
    )
    if state.get(STATE_FIELD_OUTLINE_IN_REVISION):
        updates[STATE_FIELD_OUTLINE_IN_REVISION] = []
    return updates


__all__ = ["OutlineStep", "plan_outline", "slides_allowed"]
