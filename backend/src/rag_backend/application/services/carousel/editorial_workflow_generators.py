"""Phase artifact generation helpers for the editorial workflow service.

DISTINCTNESS_REDRAFT_NOTE is fed to a re-draft when a body is a near-duplicate;
PARSE_FAILURE_REDRAFT_NOTE to the one re-draft of a slide whose copy did not parse.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import partial

import structlog

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.application.services.carousel.announced_count import (
    with_true_announcements,
)
from rag_backend.application.services.carousel.bounded_gather import gather_bounded
from rag_backend.application.services.carousel.content_distinctness import (
    find_duplicate_slide_indices,
    max_similarity_against,
)
from rag_backend.application.services.carousel.content_fail_closed import (
    SlideDraftRetryFn,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
    prompts_of,
)
from rag_backend.application.services.carousel.list_body import fresh_draft
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
    generate_outline_for_mode,
)
from rag_backend.application.services.carousel.research_synthesis import (
    synthesize_research,
)
from rag_backend.application.services.carousel.slide_policy_context import (
    slide_policy_context,
)
from rag_backend.application.services.carousel.source_settling import (
    agent_for_sources,
    settle_sources,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel import LANGUAGE_PT
from rag_backend.domain.constants.carousel_workflow import (
    DEFAULT_CONTENT_DRAFT_CONCURRENCY,
)
from rag_backend.domain.content_mode import is_pov_news
from rag_backend.domain.models.carousel_rubric import CarouselRubric, agent_for_rubric
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.pov_prompts import SlidePolicyContext
from rag_backend.domain.news_quote_cards import place_quote_cards
from rag_backend.domain.research_corrections import corrections_text
from rag_backend.domain.run_work import (
    WORK_TELLING_APART,
    WORK_WRITING,
    RunWork,
    WorkCount,
    tell_work,
)
from rag_backend.domain.source_lines import SourceBook

from .editorial_workflow_support import EditorialWorkflowStartInput

logger = structlog.get_logger(__name__)

_DRAFT_TEXT_KEY = "draft_text"
_SLIDE_INDEX_KEY = "slide_index"
_TITLE_KEY = "title"
_KEY_POINTS_KEY = "key_points"
DISTINCTNESS_REDRAFT_NOTE = (
    "Your previous draft was too similar to another slide in this carousel. "
    "Rewrite it with different wording, examples, and concrete detail so it is "
    "clearly distinct from the other slides."
)
PARSE_FAILURE_REDRAFT_NOTE = (
    "Your previous draft could not be parsed into localized slide copy. "
    "Return the slide copy in the exact requested structure with plain visible "
    "text for the heading and body, without drafting scaffold labels such as "
    "'## PT', '## EN', '**Heading:**' or '**Body:**'."
)


@dataclass(frozen=True)
class SlideDraftGenerationParams:
    """Inputs for generating slide drafts from an outline.

    previous_drafts are the prior drafts from the checkpoint, so a regeneration shows
    the model its rejected copy to diff against (which also busts the cache). mode is
    the project's content mode (role contract, POV thesis). concurrency is how many
    slides are drafted at once. only_slides limits a scoped revision to these slide
    indexes (None: all); every slide still sees the whole outline as context. book is
    what is known about the sources (None: the source lines are not touched).
    """

    outline: list[dict[str, object]]
    persona: PersonaProfile | None = None
    revision_notes: list[str] | None = None
    learned_examples: list[str] | None = None
    previous_drafts: list[dict[str, object]] | None = None
    mode: ContentModeBrief | None = None
    concurrency: int = DEFAULT_CONTENT_DRAFT_CONCURRENCY
    only_slides: frozenset[int] | None = None
    rubric: CarouselRubric | None = None
    book: SourceBook | None = None


@dataclass(frozen=True)
class ContentRegenInputs:
    """Revision notes + prior drafts bundled for one content regeneration.

    mode is the project's content mode, rubric its quality rubric, book its sources;
    scope is the slides a scoped revision may change (None: the whole deck).
    """

    revision_notes: list[str]
    previous_drafts: list[dict[str, object]] = field(default_factory=list)
    mode: ContentModeBrief | None = None
    scope: frozenset[int] | None = None
    rubric: CarouselRubric | None = None
    book: SourceBook | None = None


async def generate_outline(
    outline_agent: OutlineAgent,
    request: ModeOutlineRequest,
) -> list[dict[str, object]]:
    """Generate the carousel outline for the project's content mode."""
    outline = await generate_outline_for_mode(outline_agent, request)
    return [slide for slide in outline if isinstance(slide, dict)]


def _learned_persona_context(params: SlideDraftGenerationParams) -> str:
    """Past successful corrections as extra persona context (kept from v3)."""
    if not params.learned_examples:
        return ""
    lines = "\n".join(
        f"- {example}" for example in params.learned_examples if example.strip()
    )
    return f"Past successful corrections:\n{lines}" if lines else ""


def _joined_revision_notes(notes: list[str] | None) -> str:
    """Reviewer notes as a single block (rendered imperatively downstream)."""
    if not notes:
        return ""
    return "\n".join(note for note in notes if note.strip())


def _build_sibling_context(outline: list[dict[str, object]], current_index: int) -> str:
    """Other slides' headings + key points so the model can differentiate copy."""
    lines: list[str] = []
    for index, slide in enumerate(outline):
        if index == current_index:
            continue
        title = str(slide.get(_TITLE_KEY, "")).strip()
        points = ", ".join(
            str(p) for p in slide.get(_KEY_POINTS_KEY, []) if isinstance(p, str)
        )
        number = slide.get(_SLIDE_INDEX_KEY, index)
        lines.append(f"- Slide {number}: {title} — {points}".rstrip(" —"))
    return "\n".join(lines)


def _previous_draft_body(
    previous_drafts: list[dict[str, object]] | None, slide_index: int
) -> str:
    """Prior draft body for a slide index, or empty when this is a fresh run."""
    if not previous_drafts:
        return ""
    for draft in previous_drafts:
        if int(draft.get(_SLIDE_INDEX_KEY, -1)) == slide_index:
            return str(draft.get(_DRAFT_TEXT_KEY, ""))
    return ""


def _draft_body(draft: dict[str, object]) -> str:
    return str(draft.get(_DRAFT_TEXT_KEY, ""))


@dataclass(frozen=True)
class _SlideDraftRunner:
    """Groups draft state so per-slide helpers stay within the 3-argument limit."""

    content_agent: ContentDraftAgent
    outline: list[dict[str, object]]
    persona: PersonaProfile | None
    persona_context: str
    revision_notes: str
    previous_drafts: list[dict[str, object]] = field(default_factory=list)
    mode: ContentModeBrief | None = None
    book: SourceBook | None = None

    def _policy_at(self, index: int) -> SlidePolicyContext | None:
        """The slide's contract (and POV inputs) for role contracts."""
        return slide_policy_context(self.mode, self.outline[index])

    async def draft_at(self, index: int) -> dict[str, object]:
        slide_index = int(self.outline[index].get(_SLIDE_INDEX_KEY, 0))
        return await self._draft(
            index,
            self.revision_notes,
            _previous_draft_body(self.previous_drafts, slide_index),
        )

    async def redraft_at(self, index: int, prior_body: str) -> dict[str, object]:
        """One bounded re-draft of a near-duplicate slide.

        Feeds the too-similar body back as the previous draft plus an intensified
        distinctness note (kept alongside any active reviewer notes).
        """
        notes = f"{DISTINCTNESS_REDRAFT_NOTE}\n{self.revision_notes}".strip()
        return await self._draft(index, notes, prior_body)

    async def _draft(
        self, index: int, revision_notes: str, previous_draft: str
    ) -> dict[str, object]:
        slide = self.outline[index]
        slide_index = int(slide.get(_SLIDE_INDEX_KEY, 0))
        draft = await self.content_agent.draft_slide(
            slide_index=slide_index,
            title=str(slide.get(_TITLE_KEY, "")),
            key_points=self._key_points(slide),
            persona=self.persona,
            persona_context=self.persona_context,
            locale=LANGUAGE_PT,
            revision_notes=revision_notes,
            sibling_context=_build_sibling_context(self.outline, index),
            previous_draft=previous_draft,
            policy=self._policy_at(index),
            prompts=prompts_of(self.mode),
        )
        return settle_sources(fresh_draft({**slide, **draft}), self.book)

    @staticmethod
    def _key_points(slide: dict[str, object]) -> list[str]:
        return [str(p) for p in slide.get(_KEY_POINTS_KEY, []) if isinstance(p, str)]


def _runner(
    agent: ContentDraftAgent, params: SlideDraftGenerationParams
) -> _SlideDraftRunner:
    """The drafter of one carousel, knowing its rubric and the pages it may name."""
    return _SlideDraftRunner(
        content_agent=agent_for_sources(
            agent_for_rubric(agent, params.rubric), params.book
        ),
        outline=params.outline,
        persona=params.persona,
        persona_context=_learned_persona_context(params),
        revision_notes=_joined_revision_notes(params.revision_notes),
        previous_drafts=params.previous_drafts or [],
        mode=params.mode,
        book=params.book,
    )


def _others(bodies: list[str], index: int) -> list[str]:
    return [body for position, body in enumerate(bodies) if position != index]


async def _redraft_duplicates(
    runner: _SlideDraftRunner,
    drafts: list[dict[str, object]],
    positions: list[int],
) -> list[dict[str, object]]:
    """Re-draft each near-duplicate slide at most once, keeping the more distinct."""
    bodies = [_draft_body(draft) for draft in drafts]
    for index in find_duplicate_slide_indices(bodies):
        number = int(runner.outline[positions[index]].get(_SLIDE_INDEX_KEY, 0))
        await tell_work(RunWork(WORK_TELLING_APART, slides=(number,)))
        candidate = await runner.redraft_at(positions[index], bodies[index])
        candidate_body = _draft_body(candidate)
        others = _others(bodies, index)
        improved = max_similarity_against(
            candidate_body, others
        ) < max_similarity_against(bodies[index], others)
        if improved:
            drafts[index] = candidate
            bodies[index] = candidate_body
        else:
            logger.warning("carousel_slide_still_similar", slide_index=index)
    return drafts


def _positions(params: SlideDraftGenerationParams) -> list[int]:
    """Outline positions to draft: every slide, or the scoped ones."""
    only = params.only_slides
    return [
        position
        for position, slide in enumerate(params.outline)
        if only is None or int(slide.get(_SLIDE_INDEX_KEY, 0)) in only
    ]


async def generate_slide_drafts(
    content_agent: ContentDraftAgent,
    params: SlideDraftGenerationParams,
) -> list[dict[str, object]]:
    """Draft slide copy for each outline entry with cross-slide distinctness.

    slides are drafted concurrently (bounded, results in outline
    order). Each draft only sees its siblings' OUTLINE context, never a
    sibling's fresh draft; near-duplicates are caught and re-drafted after.
    """
    runner = _runner(content_agent, params)
    positions = _positions(params)
    count = WorkCount(WORK_WRITING, len(positions))
    await count.begin()
    drafts = await gather_bounded(
        [partial(count.after, partial(runner.draft_at, index)) for index in positions],
        params.concurrency,
    )
    redrafted = await _redraft_duplicates(runner, drafts, positions)
    if params.only_slides is None:
        redrafted = with_true_announcements(redrafted)
    return _with_quote_cards(redrafted, params.mode)


def _with_quote_cards(
    drafts: list[dict[str, object]], mode: ContentModeBrief | None
) -> list[dict[str, object]]:
    """``pov_news`` slides get their verified quote cards (by id)."""
    if mode is None or not is_pov_news(mode.content_mode):
        return drafts
    return place_quote_cards(drafts, mode.quotes)


def build_slide_draft_retry(
    content_agent: ContentDraftAgent,
    params: SlideDraftGenerationParams,
) -> SlideDraftRetryFn:
    """Build the injectable single-slide re-draft for the fail-closed chain.

    the returned callable re-drafts ONE slide (looked up by its
    ``slide_index``) with an explicit parse-failure note, returning the fresh
    normalized draft or ``None`` when the index is unknown.
    """
    notes = [PARSE_FAILURE_REDRAFT_NOTE, *(params.revision_notes or [])]
    runner = _runner(content_agent, replace(params, revision_notes=notes))
    positions = {
        int(slide.get(_SLIDE_INDEX_KEY, position + 1) or position + 1): position
        for position, slide in enumerate(params.outline)
    }

    async def _retry(slide_index: int) -> dict[str, object] | None:
        position = positions.get(slide_index)
        if position is None:
            return None
        return _without_quote_card(await runner.draft_at(position), params.mode)

    return _retry


def _without_quote_card(
    draft: dict[str, object], mode: ContentModeBrief | None
) -> dict[str, object]:
    """A re-drafted ``pov_news`` slide shows no quote card.

    The 2-card cap is per deck and a single-slide retry cannot see the other
    slides, so its ``quote_id`` (and any model-written insight) is dropped.
    """
    if mode is None or not is_pov_news(mode.content_mode):
        return draft
    (placed,) = place_quote_cards([draft], ())
    return placed


def resolve_workflow_input(
    prior: CarouselWorkflowState,
    workflow_input: EditorialWorkflowStartInput,
) -> EditorialWorkflowStartInput:
    """Merge persisted brief with caller-provided workflow input.

    What the research corrected goes first, so no writer plans from the topic alone.
    """
    brief = prior.get("brief")
    if not isinstance(brief, dict):
        return workflow_input
    raw_sources = brief.get("sources", workflow_input.sources)
    sources = raw_sources if isinstance(raw_sources, list) else workflow_input.sources
    told = (corrections_text(brief), str(brief.get("brief", workflow_input.brief)))
    return EditorialWorkflowStartInput(
        topic=str(brief.get("topic", workflow_input.topic)),
        audience=str(brief.get("audience", workflow_input.audience)),
        brief="\n\n".join(each for each in told if each),
        sources=sources,
        persona=workflow_input.persona,
        user_id=workflow_input.user_id,
        reviewer_id=workflow_input.reviewer_id,
    )


__all__ = [
    "PARSE_FAILURE_REDRAFT_NOTE",
    "ContentRegenInputs",
    "SlideDraftGenerationParams",
    "build_slide_draft_retry",
    "generate_outline",
    "generate_slide_drafts",
    "resolve_workflow_input",
    "synthesize_research",
]
