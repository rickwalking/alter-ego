"""In-graph phase artifact generation (CP-004)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import partial
from typing import Protocol, TypedDict, runtime_checkable

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.feedback_learning import FeedbackLearningLoop
from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.agents.persona_agent import PersonaAgent
from rag_backend.application.services.carousel.blog_composition import (
    research_summary_from_findings,
)
from rag_backend.application.services.carousel.content_budget_step import (
    ContentBudgetContext,
    llm_budget_fitter,
    run_content_budget_step,
)
from rag_backend.application.services.carousel.content_fail_closed import (
    SlideDraftRetryFn,
)
from rag_backend.application.services.carousel.content_feedback_lifecycle import (
    active_feedback_notes,
    consume_feedback_notes,
)
from rag_backend.application.services.carousel.content_fix_mode import (
    is_fix_revision,
)
from rag_backend.application.services.carousel.content_gate_repair import (
    GateFieldRepairer,
    LlmGateFieldRepairer,
    LlmGateRepairConfig,
)
from rag_backend.application.services.carousel.content_gate_repair_flow import (
    GateRepairContext,
    gate_violation_note,
    repair_blocked_content_gate,
    visible_copy_changed,
)
from rag_backend.application.services.carousel.copy_budget_fit_llm import (
    CopyBudgetFitter,
)
from rag_backend.application.services.carousel.editorial_visual_pipeline import (
    CarouselImageGenerationContext,
    apply_design_tokens,
    ensure_slides_from_outline,
    generate_carousel_images,
)
from rag_backend.application.services.carousel.low_voices import (
    LowVoices,
    raise_low_voices,
)
from rag_backend.application.services.carousel.persona_slide_scoring import (
    SlideVoiceScoring,
    score_slide_voices,
)
from rag_backend.application.services.carousel.revision_scope import (
    keep_unscoped_slides,
    scoped_draft_updates,
)
from rag_backend.application.services.carousel.source_book import source_book
from rag_backend.application.services.carousel.source_settling import (
    planned_without_unknown,
    with_true_sources,
)
from rag_backend.application.services.carousel.story_check import (
    StoryChecker,
    StoryStep,
    story_step,
    told_drafts,
)
from rag_backend.application.services.carousel.text_wish import (
    TextReviser,
    TextWishStep,
    changed_by,
    texts_as_asked,
    without_answer,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.application.services.image_provider_registry import (
    ImageProviderRegistry,
)
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.constants.carousel_rubric import STATE_KEY_RUBRIC_SCORES
from rag_backend.domain.constants.carousel_workflow import (
    DEFAULT_CONTENT_DRAFT_CONCURRENCY,
    DESIGN_VALIDATION_RECOVERY_HINT,
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_STATUS_FAILED,
    WORKFLOW_ERROR_KEY,
)
from rag_backend.domain.constants.content_feedback import (
    FEEDBACK_STATUS_APPLIED,
    FEEDBACK_STATUS_UNCHANGED,
)
from rag_backend.domain.constants.content_gate_repair import LOG_CONTENT_FIX_REVISION
from rag_backend.domain.constants.presentation_policy import (
    DEFAULT_PRESENTATION_POLICY_VERSION,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_DESIGN_RECOVERY_HINT,
    STATE_FIELD_OUTLINE_CHANGED_SLIDES,
    STATE_FIELD_PERSONA_SCORES,
    STATE_FIELD_PRESENTATION_VALIDATION,
    STATE_FIELD_RESEARCH_FINDINGS,
    STATE_FIELD_SLIDE_DRAFTS,
)
from rag_backend.domain.protocols.carousel_rubric import RubricJudge
from rag_backend.domain.protocols.recent_hooks import RecentHookReader
from rag_backend.domain.source_lines import SourceBook
from rag_backend.infrastructure.external.openai_embeddings import (  # type: ignore[attr-defined]
    OpenAIEmbeddings,
)

from .carousel_rubric_step import CarouselRubricStep, RubricScoreInput
from .claims_gate import (
    add_claims,
    cited_passages,
    with_cited_sources,
)
from .content_mode_brief import ContentModeBrief, load_content_mode_brief, prompts_of
from .content_review_step import (
    ContentPhaseUpdates,
    ContentReviewContext,
    RedraftTranslator,
    review_content,
)
from .editorial_distribution_pack import (
    DistributionBuildContext,
    build_editorial_distribution_updates,
)
from .editorial_workflow_generators import (
    ContentRegenInputs,
    SlideDraftGenerationParams,
    build_slide_draft_retry,
    generate_slide_drafts,
    resolve_workflow_input,
)
from .editorial_workflow_support import (
    EditorialWorkflowStartInput,
    publish_workflow_artifacts_from_updates,
)
from .final_review_scores import FinalScores, score_final_text
from .json_answers import JsonAnswers
from .localized_rows_sync import sync_rows_to_localized
from .outline_by_mode import picked_hook_updates
from .outline_normalize import normalize_editorial_outline
from .outline_rewrite import replanned_slides, replanned_updates, rewrite_scope
from .outline_step import OutlineStep, plan_outline

logger = structlog.get_logger()


@dataclass
class PhaseArtifactRunnerConfig:
    """``slide_draft_retry`` is the single-slide re-draft used by the fail-closed
    content chain (a ContentDraftAgent-backed retry when None). ``draft_concurrency``
    bounds how many slides are drafted and persona-scored at once. ``gate_repairer``
    rewrites only the fields a blocked content gate names; when unset,
    ``gate_repair_tracing`` turns on the fast-model repairer built from ``llm``, and
    with neither it is off. ``rubric_judge`` scores the drafts against the
    carousel's quality rubric (no judge: no scores). ``budget_fitter`` shortens the
    fields over their copy budget right before the content review is built; when
    unset, ``budget_fit_tracing`` turns on the fast-model fitter built from ``llm``.
    ``text_reviser`` changes only what a person's note is about (unset: such a note
    drafts the slides again). ``story_checker`` corrects texts that tell an experience
    the author never told (unset: nobody checks). ``translation_answers`` asks the EN
    slide translation with JSON retries and the fallback model; unset, it is one plain call on ``llm``.
    """

    outline_agent: OutlineAgent
    content_agent: ContentDraftAgent
    llm: BaseChatModel
    image_registry: ImageProviderRegistry | None = None
    db: AsyncSession | None = None
    recent_hooks: RecentHookReader | None = None
    workflow_input: EditorialWorkflowStartInput | None = None
    slide_draft_retry: SlideDraftRetryFn | None = None
    draft_concurrency: int = DEFAULT_CONTENT_DRAFT_CONCURRENCY
    gate_repairer: GateFieldRepairer | None = None
    gate_repair_tracing: Callable[[], RunnableConfig] | None = None
    rubric_judge: RubricJudge | None = None
    budget_fitter: CopyBudgetFitter | None = None
    budget_fit_tracing: Callable[[], RunnableConfig] | None = None
    translation_answers: JsonAnswers | None = None
    text_reviser: TextReviser | None = None
    story_checker: StoryChecker | None = None


def _state_policy_version(state: CarouselWorkflowState) -> str | None:
    """Resolve the seeded presentation policy version from workflow state."""
    value = state.get("presentation_policy_version")
    return value if isinstance(value, str) and value.strip() else None


def _llm_gate_repairer(config: PhaseArtifactRunnerConfig) -> GateFieldRepairer | None:
    """The fast-model field repairer, on when tracing is configured."""
    if config.gate_repair_tracing is None:
        return None
    return LlmGateFieldRepairer(
        LlmGateRepairConfig(llm=config.llm, runnable_config=config.gate_repair_tracing)
    )


def _settle_used_notes(
    state: CarouselWorkflowState,
    updates: dict[str, object],
) -> dict[str, object]:
    """The notes a regeneration used move to the history.

    A note is recorded as "unchanged" when the visible slide copy did not change.
    """
    status = (
        FEEDBACK_STATUS_APPLIED
        if visible_copy_changed(state, updates)
        else FEEDBACK_STATUS_UNCHANGED
    )
    return consume_feedback_notes(state, PHASE_CONTENT, status)


async def _outline_slides(
    db: AsyncSession, state: CarouselWorkflowState, outline: list[object]
) -> list[SlideData]:
    return await ensure_slides_from_outline(
        db,
        str(state.get("project_id", "")),
        [slide for slide in outline if isinstance(slide, dict)],
    )


async def _design_tokens_updates(
    db: AsyncSession, state: CarouselWorkflowState, outline: list[object]
) -> dict[str, object]:
    slides = await _outline_slides(db, state, outline)
    if not slides:
        return {}
    await apply_design_tokens(db, str(state.get("project_id", "")), slides)
    return {"design_applied": True}


class DistributionCheckParams(TypedDict):
    state: CarouselWorkflowState
    outline: object
    slide_drafts: object
    updates: dict[str, object]
    linkedin: bool


class PhaseArtifactRunner:
    """Generate phase artifacts inside LangGraph nodes before human gates."""

    def __init__(
        self,
        config: PhaseArtifactRunnerConfig,
    ) -> None:
        self._outline_agent = config.outline_agent
        self._content_agent = config.content_agent
        self._llm = config.llm
        self._image_registry = config.image_registry
        self._db = config.db
        self._recent_hooks = config.recent_hooks
        self._workflow_input = config.workflow_input
        self._slide_draft_retry = config.slide_draft_retry
        self._draft_concurrency = config.draft_concurrency
        self._gate_repair_tracing = config.gate_repair_tracing
        self._gate_repairer = config.gate_repairer or _llm_gate_repairer(config)
        self._rubric_judge = config.rubric_judge
        self._rubric = CarouselRubricStep(db=config.db, judge=config.rubric_judge)
        self._budget_fit_tracing = config.budget_fit_tracing
        self._translation_answers = config.translation_answers
        self._text_reviser = config.text_reviser
        self._story_checker = config.story_checker
        self._budget_fitter = config.budget_fitter or llm_budget_fitter(
            config.llm, config.budget_fit_tracing
        )

    def with_context(
        self,
        *,
        db: AsyncSession | None = None,
        recent_hooks: RecentHookReader | None = None,
        workflow_input: EditorialWorkflowStartInput | None = None,
    ) -> PhaseArtifactRunner:
        """Return a runner scoped to the current resume/request context."""
        return PhaseArtifactRunner(
            PhaseArtifactRunnerConfig(
                outline_agent=self._outline_agent,
                content_agent=self._content_agent,
                llm=self._llm,
                image_registry=self._image_registry,
                db=db if db is not None else self._db,
                recent_hooks=recent_hooks or self._recent_hooks,
                workflow_input=workflow_input or self._workflow_input,
                slide_draft_retry=self._slide_draft_retry,
                draft_concurrency=self._draft_concurrency,
                gate_repairer=self._gate_repairer,
                translation_answers=self._translation_answers,
                text_reviser=self._text_reviser,
                story_checker=self._story_checker,
                gate_repair_tracing=self._gate_repair_tracing,
                rubric_judge=self._rubric_judge,
                budget_fitter=self._budget_fitter,
                budget_fit_tracing=self._budget_fit_tracing,
            )
        )

    @staticmethod
    def _normalize_outline_in_state(
        state: CarouselWorkflowState,
    ) -> tuple[CarouselWorkflowState, dict[str, object]]:
        """Normalize outline dicts in state if they differ from persisted format."""
        updates: dict[str, object] = {}
        raw_outline = state.get("outline")
        if not isinstance(raw_outline, list):
            return state, updates
        outline_dicts = [slide for slide in raw_outline if isinstance(slide, dict)]
        if not outline_dicts:
            return state, updates
        normalized_outline = normalize_editorial_outline(outline_dicts)
        from rag_backend.application.services.carousel.workflow_state_sanitize import (
            workflow_artifacts_differ,
        )

        if not workflow_artifacts_differ(outline_dicts, normalized_outline):
            return state, updates
        updates["outline"] = normalized_outline
        state = {**state, "outline": normalized_outline}  # type: ignore[arg-type]
        return state, updates

    @staticmethod
    async def _publish_phase_updates(
        state: CarouselWorkflowState,
        phase: str,
        updates: dict[str, object],
    ) -> None:
        """Publish phase artifact updates to the event stream if present."""
        if not updates:
            return
        project_id = str(state.get("project_id", ""))
        if not project_id:
            return
        await publish_workflow_artifacts_from_updates(project_id, phase, updates)

    async def _regen_inputs(self, state: CarouselWorkflowState) -> ContentRegenInputs:
        """Reviewer notes, the prior drafts and the content mode for a regeneration.

        A revision also gets the gate's blocking violations, and the owner's notes name
        the slides it may change.
        """
        replanned = replanned_slides(state)
        prior_drafts = [
            draft
            for position, draft in enumerate(state.get("slide_drafts") or [], 1)
            if isinstance(draft, dict) and position not in replanned
        ]
        notes = self._content_revision_notes(state)
        violations = gate_violation_note(state) if notes else None
        mode = with_cited_sources(await self._mode_brief(state), state)
        return ContentRegenInputs(
            revision_notes=[*notes, violations] if violations else notes,
            previous_drafts=prior_drafts,
            mode=mode,
            book=self._book(state, mode),
            scope=rewrite_scope(state, notes),
            rubric=await self._rubric.project_rubric(str(state.get("project_id", ""))),
        )

    def _book(
        self, state: CarouselWorkflowState, mode: ContentModeBrief | None
    ) -> SourceBook | None:
        """What is known about the carousel's sources, and what a person asked for."""
        if self._workflow_input is None:
            return None
        given = resolve_workflow_input(state, self._workflow_input)
        return source_book(given, mode, self._content_revision_notes(state))

    async def _mode_brief(
        self, state: CarouselWorkflowState
    ) -> ContentModeBrief | None:
        """The project's content mode, read from its row (ADR-0021 D4)."""
        return await load_content_mode_brief(self._db, str(state.get("project_id", "")))

    async def _with_prompts(
        self, state: CarouselWorkflowState, resolved: EditorialWorkflowStartInput
    ) -> EditorialWorkflowStartInput:
        """``resolved`` with the prompt pack of the project's business profile."""
        return replace(resolved, prompts=prompts_of(await self._mode_brief(state)))

    async def _outline(
        self, state: CarouselWorkflowState, resolved: EditorialWorkflowStartInput
    ) -> dict[str, object]:
        """A new slide plan, or the seen one changed the way the person asked."""
        step = OutlineStep(
            agent=self._outline_agent,
            workflow_input=resolved,
            brief=await self._mode_brief(state),
            db=self._db,
            recent_hooks=self._recent_hooks,
        )
        planned = planned_without_unknown(await plan_outline(step, state))
        return {**planned, **replanned_updates(state, planned["outline"])}

    async def ensure_for_phase(self, state: CarouselWorkflowState) -> dict[str, object]:
        """Build missing artifacts for the active workflow phase."""
        phase = str(state.get("current_phase", ""))
        if self._workflow_input is None:
            return {}
        resolved = resolve_workflow_input(state, self._workflow_input)
        state, outline_updates = self._normalize_outline_in_state(state)
        updates: dict[str, object] = {**outline_updates}

        if phase == PHASE_OUTLINE and not state.get("outline"):
            updates.update(await self._outline(state, resolved))
        elif phase == PHASE_OUTLINE:
            brief = await self._mode_brief(state)
            updates.update(picked_hook_updates(brief, state["outline"]))
        elif phase == PHASE_CONTENT:
            resolved = await self._with_prompts(state, resolved)
            updates.update(
                await self._ensure_content_artifacts(state, resolved, updates)
            )
        elif phase == PHASE_DESIGN:
            updates.update(await self._ensure_design_artifacts(state, updates))
        elif phase == PHASE_IMAGES:
            updates.update(await self._ensure_image_artifacts(state))
        if phase in {PHASE_CONTENT, PHASE_DESIGN}:
            await sync_rows_to_localized(
                self._db, str(state.get("project_id", "")), {**state, **updates}
            )

        await self._publish_phase_updates(state, phase, updates)
        return updates

    @staticmethod
    async def _resolve_outline(
        pending: dict[str, object],
        state: CarouselWorkflowState,
    ) -> tuple[list[object], dict[str, object]]:
        """Resolve and normalize the outline from pending/state."""
        updates: dict[str, object] = {}
        raw_outline = pending.get("outline") or state.get("outline") or []
        outline: list[object] = raw_outline  # type: ignore[assignment]
        if isinstance(raw_outline, list):
            outline_dicts = [slide for slide in raw_outline if isinstance(slide, dict)]
            if outline_dicts:
                from rag_backend.application.services.carousel.workflow_state_sanitize import (
                    workflow_artifacts_differ,
                )

                normalized_outline = normalize_editorial_outline(outline_dicts)
                if workflow_artifacts_differ(outline_dicts, normalized_outline):
                    outline = normalized_outline
                    updates["outline"] = normalized_outline
        return outline, updates

    async def _build_distribution_if_needed(
        self,
        state: CarouselWorkflowState,
        outline: list[object],
        config: tuple[object, dict[str, object]],
    ) -> dict[str, object]:
        """Build editorial distribution if conditions are met.

        The LinkedIn posts imitate the owner's writing, so only the personal pack
        gets them.
        """
        slide_drafts, updates = config
        if self._db is None:
            return {}
        mode = await self._mode_brief(state)
        prompts = prompts_of(mode)
        personal = prompts.pack == PROMPT_PACK_LEGACY
        if not self._should_build_distribution(
            DistributionCheckParams(
                state=state,
                outline=outline,
                slide_drafts=slide_drafts,
                updates=updates,
                linkedin=personal,
            )
        ):
            return {}
        from rag_backend.infrastructure.container import get_container

        container = get_container()
        return await build_editorial_distribution_updates(
            DistributionBuildContext(
                db=self._db,
                llm=self._llm,
                project_id=str(state.get("project_id", "")),
                outline=[slide for slide in outline if isinstance(slide, dict)],
                slide_drafts=[
                    slide for slide in slide_drafts if isinstance(slide, dict)
                ],
                research_summary=research_summary_from_findings(
                    state.get(STATE_FIELD_RESEARCH_FINDINGS)
                ),
                translation_answers=self._translation_answers,
                book=self._book(state, mode),
            ),
            linkedin_generator=(
                container.linkedin_post_generator() if personal else None
            ),
        )

    async def _ensure_content_artifacts(
        self,
        state: CarouselWorkflowState,
        resolved: EditorialWorkflowStartInput,
        pending: dict[str, object],
    ) -> dict[str, object]:
        updates: dict[str, object] = {}
        outline, outline_updates = await self._resolve_outline(pending, state)
        updates.update(outline_updates)
        replanned = replanned_slides(state)
        if not replanned and await self._change_as_asked(state, updates, resolved):
            return updates
        updates.update(without_answer(state))
        if not replanned and is_fix_revision(state):
            return await self._fix_content_gate(state, updates, resolved)
        regen = await self._regen_inputs(state)
        regenerated = isinstance(outline, list) and bool(
            not state.get("slide_drafts") or regen.revision_notes or replanned
        )
        if regenerated:
            draft_updates = await self._generate_content_drafts(
                resolved, outline, regen
            )
            if draft_updates.get("phase_status") == PHASE_STATUS_FAILED:
                return draft_updates
            draft_updates["slide_drafts"] = with_true_sources(
                await told_drafts(
                    self._story_step(state, resolved, regen.mode),
                    draft_updates["slide_drafts"],
                    regen.scope,
                ),
                regen.book,
            )
            updates.update(scoped_draft_updates(state, draft_updates, regen.scope))
        slide_drafts = updates.get("slide_drafts") or state.get("slide_drafts") or []
        persona_updates = await self._score_content_drafts(
            resolved, slide_drafts, state.get(STATE_FIELD_PERSONA_SCORES)
        )
        updates.update(persona_updates)
        if regenerated:
            updates.update(
                await self._raise_low_voices(
                    resolved,
                    (outline, regen, self._story_step(state, resolved, regen.mode)),
                    updates,
                )
            )
            slide_drafts = updates.get("slide_drafts") or slide_drafts
        updates.update(
            await self._rubric.score(
                RubricScoreInput(
                    project_id=str(state.get("project_id", "")),
                    rubric=regen.rubric,
                    slide_drafts=slide_drafts,
                    regenerated=regenerated,
                    previous_scores=state.get(STATE_KEY_RUBRIC_SCORES),
                    passages=cited_passages(state, outline),
                    note=prompts_of(regen.mode).notes.review,
                )
            )
        )
        distribution = await self._build_distribution_if_needed(
            state, outline, (slide_drafts, updates)
        )
        updates.update(distribution)
        updates.update(await self._apply_content_design(state, outline))
        from rag_backend.application.services.carousel.workflow_state_sanitize import (
            SanitizeWorkflowStateCommand,
            sanitize_workflow_state_artifacts,
        )

        sanitized_state = sanitize_workflow_state_artifacts(
            SanitizeWorkflowStateCommand(
                state={
                    **state,
                    **updates,
                    "outline": updates.get("outline") or state.get("outline") or [],
                    "slide_drafts": updates.get("slide_drafts")
                    or state.get("slide_drafts")
                    or [],
                },
                policy_version=_state_policy_version(state)
                or DEFAULT_PRESENTATION_POLICY_VERSION,
                rebuild_validation=False,
            ),
        )
        if isinstance(sanitized_state.get("outline"), list):
            updates["outline"] = sanitized_state["outline"]
        if isinstance(sanitized_state.get("slide_drafts"), list):
            updates["slide_drafts"] = sanitized_state["slide_drafts"]
        fit = await run_content_budget_step(
            self._budget_fitter,
            ContentBudgetContext(
                state=state,
                updates=updates,
                slide_drafts=sanitized_state.get("slide_drafts") or [],
                style_guide=self._style_guide(resolved),
                persona=resolved.persona,
                hook_text=regen.mode.hook_text if regen.mode else "",
                outline=outline,
                scope=regen.scope,
                scorer=partial(self._score_content_drafts, resolved),
            ),
        )
        await review_content(
            self._db,
            ContentPhaseUpdates(state, updates),
            ContentReviewContext(
                project_id=str(state.get("project_id", "")),
                slide_drafts=fit.slide_drafts,
                translations_en=fit.translations_en,
                retry_draft=self._resolve_slide_draft_retry(resolved, outline, regen),
                policy_version=_state_policy_version(state),
                translate_slides=RedraftTranslator(
                    self._llm, self._translation_answers, regen.mode
                ),
                scope=regen.scope if regenerated else None,
            ),
        )
        updates.update(
            await repair_blocked_content_gate(
                state,
                updates,
                replace(
                    self._gate_repair(state, resolved),
                    compare=regenerated,
                    scope=regen.scope,
                ),
            )
        )
        add_claims(state, updates)
        if regenerated:
            updates.update(_settle_used_notes(state, updates))
            updates[STATE_FIELD_OUTLINE_CHANGED_SLIDES] = []
        return updates

    async def _fix_content_gate(
        self,
        state: CarouselWorkflowState,
        updates: dict[str, object],
        resolved: EditorialWorkflowStartInput,
    ) -> dict[str, object]:
        """A fix revision: only the blocked fields are rewritten, nothing re-drafted.

        The repaired slides are voice-scored again; a slide whose copy kept its
        fingerprint keeps its score, so only the rewritten slides reach the judge.
        """
        logger.info(LOG_CONTENT_FIX_REVISION, project_id=str(state.get("project_id")))
        updates.update(
            await repair_blocked_content_gate(
                state, updates, self._gate_repair(state, resolved)
            )
        )
        await self._settle_rewrite(state, updates, resolved)
        return updates

    async def _change_as_asked(
        self,
        state: CarouselWorkflowState,
        updates: dict[str, object],
        resolved: EditorialWorkflowStartInput,
    ) -> bool:
        """Change what a person's note is about (in place); False for a new draft."""
        brief = await self._mode_brief(state)
        step = TextWishStep(
            reviser=self._text_reviser,
            topic=resolved.topic,
            voice=self._style_guide(resolved),
            brief=brief,
            story=self._story_step(state, resolved, brief),
            book=self._book(state, brief),
        )
        asked = await texts_as_asked(step, state)
        if asked is None:
            return False
        updates.update(asked)
        if scope := changed_by(asked):
            updates.update(
                await repair_blocked_content_gate(
                    state, updates, self._gate_repair(state, resolved)
                )
            )
            updates.update(keep_unscoped_slides({**state, **asked}, updates, scope))
        await self._settle_rewrite(state, updates, resolved)
        return True

    def _story_step(
        self,
        state: CarouselWorkflowState,
        resolved: EditorialWorkflowStartInput,
        brief: ContentModeBrief | None,
    ) -> StoryStep:
        """The check that no text tells what the author never told."""
        given = (resolved, brief, self._style_guide(resolved))
        return story_step(self._story_checker, state, given)

    async def _settle_rewrite(
        self,
        state: CarouselWorkflowState,
        updates: dict[str, object],
        resolved: EditorialWorkflowStartInput,
    ) -> None:
        """Score the rewritten slides, check their claims and close the notes."""
        drafts = updates.get(STATE_FIELD_SLIDE_DRAFTS) or state.get(
            STATE_FIELD_SLIDE_DRAFTS
        )
        updates.update(
            await self._score_content_drafts(
                resolved, drafts, state.get(STATE_FIELD_PERSONA_SCORES)
            )
        )
        add_claims(state, updates)
        updates.update(_settle_used_notes(state, updates))

    def _style_guide(self, resolved: EditorialWorkflowStartInput) -> str:
        """The style guide for the field rewrites, after what the writer was told.

        Without a persona the personal pack has none; a company's comes from its profile.
        """
        prompts, persona, guide = resolved.prompts, resolved.persona, ""
        if prompts.pack != PROMPT_PACK_LEGACY:
            guide = PersonaAgent.company_style_guide(prompts, persona)
        elif persona is not None:
            guide = PersonaAgent(persona, self._llm, prompts).style_guide()
        if prompts.notes.writing:
            return PersonaAgent.rewriting_guide(prompts, guide)
        return guide

    def _gate_repair(
        self, state: CarouselWorkflowState, resolved: EditorialWorkflowStartInput
    ) -> GateRepairContext:
        """What the targeted field repair of the content gate needs."""
        return GateRepairContext(
            repairer=self._gate_repairer,
            style_guide=self._style_guide(resolved),
            project_id=str(state.get("project_id", "")),
            phrases=tuple(resolved.persona.preferred_phrases)
            if resolved.persona
            else (),
        )

    def _resolve_slide_draft_retry(
        self,
        resolved: EditorialWorkflowStartInput,
        outline: object,
        regen: ContentRegenInputs | None = None,
    ) -> SlideDraftRetryFn | None:
        """Injected retry double when configured, else the agent-backed retry.

        The re-draft of a blocking slide carries the reviewer notes of
        this regeneration too, so a retried slide does not ignore the feedback.
        """
        if self._slide_draft_retry is not None:
            return self._slide_draft_retry
        if not isinstance(outline, list):
            return None
        outline_dicts = [slide for slide in outline if isinstance(slide, dict)]
        if not outline_dicts:
            return None
        return build_slide_draft_retry(
            self._content_agent,
            SlideDraftGenerationParams(
                outline=outline_dicts,
                persona=resolved.persona,
                revision_notes=(regen.revision_notes or None) if regen else None,
                mode=regen.mode if regen else None,
                rubric=regen.rubric if regen else None,
                book=regen.book if regen else None,
            ),
        )

    async def _generate_content_drafts(
        self,
        resolved: EditorialWorkflowStartInput,
        outline: list[object],
        regen: ContentRegenInputs,
    ) -> dict[str, object]:
        learned_examples = await self._load_learned_examples(resolved)
        try:
            slide_drafts = await generate_slide_drafts(
                self._content_agent,
                SlideDraftGenerationParams(
                    outline=[slide for slide in outline if isinstance(slide, dict)],
                    persona=resolved.persona,
                    revision_notes=regen.revision_notes or None,
                    learned_examples=learned_examples or None,
                    previous_drafts=regen.previous_drafts or None,
                    mode=regen.mode,
                    concurrency=self._draft_concurrency,
                    only_slides=regen.scope,
                    rubric=regen.rubric,
                    book=regen.book,
                ),
            )
        except ValueError as exc:
            if str(exc) == ERR_INVALID_JSON:
                return {
                    "phase_status": PHASE_STATUS_FAILED,
                    WORKFLOW_ERROR_KEY: ERR_INVALID_JSON,
                }
            raise
        return {"slide_drafts": slide_drafts}

    async def rescore_edited_content(
        self, state: CarouselWorkflowState
    ) -> dict[str, object]:
        """Re-score the slides a reviewer edited on the edits-only (parked) path.

        The replay of a parked content review reuses the reviewed artifacts and
        never regenerates; without this the persona gate kept the pre-edit
        scores, so a hand edit could never clear it. Unchanged slides keep their
        scores (their text fingerprint still matches); only edited ones are judged.
        """
        if self._workflow_input is None:
            return {}
        resolved = resolve_workflow_input(state, self._workflow_input)
        return await self._score_content_drafts(
            await self._with_prompts(state, resolved),
            state.get(STATE_FIELD_SLIDE_DRAFTS),
            state.get(STATE_FIELD_PERSONA_SCORES),
        )

    async def score_final_text(self, state: CarouselWorkflowState) -> FinalScores:
        """Score the saved text of a company's carousel, unless it is scored already."""
        return await score_final_text(self._rubric, state)

    async def _score_content_drafts(
        self,
        resolved: EditorialWorkflowStartInput,
        slide_drafts: object,
        previous: object,
    ) -> dict[str, object]:
        if resolved.persona is None:
            return {}
        if not isinstance(slide_drafts, list) or not slide_drafts:
            return {}
        return {
            STATE_FIELD_PERSONA_SCORES: await self._score_slides(
                slide_drafts,
                PersonaAgent(resolved.persona, self._llm, resolved.prompts),
                previous,
            )
        }

    async def _raise_low_voices(
        self,
        resolved: EditorialWorkflowStartInput,
        plan: tuple[object, ContentRegenInputs, StoryStep],
        updates: Mapping[str, object],
    ) -> dict[str, object]:
        """More tries at the slides under the voice limit, before a person reads."""
        outline, regen, story = plan
        if resolved.persona is None:
            return {}
        return await raise_low_voices(
            LowVoices(
                agent=PersonaAgent(resolved.persona, self._llm, resolved.prompts),
                prompts=resolved.prompts,
                outline=outline,
                updates=updates,
                scorer=partial(self._score_content_drafts, resolved),
                scope=regen.scope,
                concurrency=self._draft_concurrency,
                policy_version=regen.mode.policy.version if regen.mode else "",
                project_id=story.project_id,
                checker=partial(told_drafts, story),
            )
        )

    async def _score_slides(
        self,
        slide_drafts: list[object],
        judge: PersonaAgent,
        previous: object = None,
    ) -> dict[str, object]:
        """Slides are scored concurrently (bounded) and keyed back in slide order.

        Each is retried once on the queue's next model (the fallback judge); a
        slide the judge never scored is left out; scores are stored on 0-100. A
        slide whose copy matches the fingerprint of its ``previous`` entry keeps
        that entry (``persona_slide_scoring``).
        """
        return await score_slide_voices(
            SlideVoiceScoring(
                slide_drafts=slide_drafts,
                judge=judge,
                fallback=_fallback_judge(judge),
                previous=previous,
                concurrency=self._draft_concurrency,
            )
        )

    async def _apply_content_design(
        self,
        state: CarouselWorkflowState,
        outline: object,
    ) -> dict[str, object]:
        if self._db is None or not isinstance(outline, list):
            return {}
        return await _design_tokens_updates(self._db, state, outline)

    @staticmethod
    def _should_build_distribution(
        params: DistributionCheckParams,
    ) -> bool:
        if not isinstance(params["outline"], list) or not isinstance(
            params["slide_drafts"], list
        ):
            return False
        if not params["slide_drafts"]:
            return False
        drafts_were_generated = "slide_drafts" in params["updates"]
        needs_distribution = not params["state"].get("caption") or not params[
            "state"
        ].get("blog_markdown")
        needs_distribution = needs_distribution or (
            params["linkedin"]
            and not (
                params["state"].get("linkedin_post_pt")
                and params["state"].get("linkedin_post_en")
            )
        )
        return drafts_were_generated or needs_distribution

    @staticmethod
    def _content_revision_notes(state: CarouselWorkflowState) -> list[str]:
        return active_feedback_notes(state, PHASE_CONTENT)

    async def _load_learned_examples(
        self, resolved: EditorialWorkflowStartInput
    ) -> list[str]:
        """Past corrections of the persona, when the carousel speaks as that persona."""
        persona = resolved.persona
        if persona is None or self._db is None:
            return []
        if not resolved.prompts.speaks_as(persona.name):
            return []
        feedback_loop = FeedbackLearningLoop(
            session=self._db,
            embeddings=OpenAIEmbeddings(),
        )
        return await feedback_loop.get_relevant_examples(str(persona.id))

    async def _ensure_design_artifacts(
        self,
        state: CarouselWorkflowState,
        pending: dict[str, object],
    ) -> dict[str, object]:
        """Apply design tokens AND re-validate localized slides.

        Validation runs on EVERY execution — the 38affb3e dead-end happened
        because the design ensure re-applied tokens unconditionally but never
        validated, so the stored report went stale by omission.
        """
        updates = await self._apply_design_tokens_updates(state, pending)
        updates.update(self._design_validation_updates(state))
        return updates

    async def _apply_design_tokens_updates(
        self,
        state: CarouselWorkflowState,
        pending: dict[str, object],
    ) -> dict[str, object]:
        if self._db is None:
            return {}
        outline = pending.get("outline") or state.get("outline") or []
        if not isinstance(outline, list):
            return {}
        return await _design_tokens_updates(self._db, state, outline)

    @staticmethod
    def _design_validation_updates(
        state: CarouselWorkflowState,
    ) -> dict[str, object]:
        """Fresh presentation validation for the design ensure.

        Stores a new report (``validated_at`` advances) plus the recovery hint
        while the report still blocks; the hint is cleared once it passes.
        """
        from rag_backend.application.services.carousel.presentation_review import (
            WORKFLOW_STATE_LOCALIZED_SLIDES_KEY,
            WORKFLOW_STATE_PRESENTATION_POLICY_VERSION_KEY,
            validate_localized_slides,
            validation_report_to_dict,
        )

        localized = state.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY)
        slides = (
            [slide for slide in localized if isinstance(slide, dict)]
            if isinstance(localized, list)
            else []
        )
        if not slides:
            return {}
        policy_raw = state.get(WORKFLOW_STATE_PRESENTATION_POLICY_VERSION_KEY)
        report = validate_localized_slides(
            slides,
            policy_version=str(policy_raw) if policy_raw else None,
        )
        updates: dict[str, object] = {
            STATE_FIELD_PRESENTATION_VALIDATION: validation_report_to_dict(report),
            STATE_FIELD_DESIGN_RECOVERY_HINT: (
                DESIGN_VALIDATION_RECOVERY_HINT if report.blocking else ""
            ),
        }
        add_claims(state, updates)
        return updates

    async def _ensure_image_artifacts(
        self,
        state: CarouselWorkflowState,
    ) -> dict[str, object]:
        if self._db is None or self._image_registry is None:
            return {}
        outline = state.get("outline") or []
        if not isinstance(outline, list):
            return {}
        slides = await _outline_slides(self._db, state, outline)
        if not slides:
            return {}
        assets = await generate_carousel_images(
            self._db,
            CarouselImageGenerationContext(
                project_id=str(state.get("project_id", "")),
                slides=slides,
                image_registry=self._image_registry,
            ),
        )
        return {"image_assets": assets, "design_applied": True}


__all__ = ["PhaseArtifactRunner"]


@runtime_checkable
class _FallbackModel(Protocol):
    """A chat model that hands a call to the next model of the queue.

    Mirrors ``HasFallback`` without an application→infrastructure import.
    """

    def as_fallback(self) -> BaseChatModel | None:
        """The model to re-issue a call on, or None when there is none."""
        ...


def _fallback_judge(judge: PersonaAgent) -> PersonaAgent | None:
    """``judge`` on its model's fallback model, with the same prompts.

    The content-generation scoring retries a timed-out judge on the next
    model of the role's queue, exactly like the editorial slide fix
    (``carousel_slide_fix._fallback_judge``).
    """
    if not isinstance(judge.llm, _FallbackModel):
        return None
    fallback = judge.llm.as_fallback()
    if fallback is None:
        return None
    return PersonaAgent(judge.persona, fallback, judge.prompts)
