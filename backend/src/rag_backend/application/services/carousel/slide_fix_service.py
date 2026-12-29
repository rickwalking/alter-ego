"""Model fix of the slides still failing at a content/design gate.

Runs after the deterministic gate repair, only for the autopilot:

1. read the gate's checkpoint copy (``load_gate_source``, as the repair);
2. pick the failing slides: blocking violations, or a voice score under the
   floor at the content gate;
3. fix them in parallel (bounded by ``CONTENT_DRAFT_CONCURRENCY``), at most
   ``AUTOPILOT_AUTOFIX_ATTEMPTS`` model attempts each (``slide_fix_loop``);
4. write the fixed slides once, through the reviewer-edit path (an unfixed slide
   whose best attempt breaks fewer copy rules is written too, so its fixes stay)
   (``apply_localized_slide_edits``) plus their new voice scores, under the
   project lock and the lock-version CAS. ``slide_drafts``,
   ``localized_slides``, ``translations_en``, ``presentation_validation``,
   ``content_gate_validation`` and ``persona_scores`` therefore stay in step.

No model call runs under the lock. A tick that crashes before the write
writes nothing; one that loses the CAS writes nothing and reports a conflict.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import partial
from typing import cast

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.bounded_gather import gather_bounded
from rag_backend.application.services.carousel.claims_gate import slide_source
from rag_backend.application.services.carousel.localized_rows_sync import (
    sync_rows_to_localized,
)
from rag_backend.application.services.carousel.owner_autofix_lock import (
    AutofixConflictError,
    LockedWrite,
    write_locked,
)
from rag_backend.application.services.carousel.owner_autofix_source import (
    AutofixSource,
    AutofixSourceRequest,
    WorkflowStateStore,
    load_gate_source,
)
from rag_backend.application.services.carousel.persona_slide_scoring import (
    VOICE_TEXT_FINGERPRINT_KEY,
    says_person_text,
    text_fingerprint,
    voice_text,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    apply_localized_slide_edits,
)
from rag_backend.application.services.carousel.slide_fix_loop import (
    LoopContext,
    fix_slide,
)
from rag_backend.application.services.carousel.slide_fix_targets import (
    TargetQuery,
    TargetSelection,
    select_targets,
    slide_scores,
)
from rag_backend.application.services.carousel.slide_fix_types import (
    DeckContext,
    SlideFixCommand,
    SlideFixOutcome,
    SlideFixResult,
    SlideFixSettings,
    SlideFixTools,
    SlideTarget,
    VoiceNotes,
)
from rag_backend.application.services.carousel.slide_plan import planned_facts
from rag_backend.domain.constants.carousel_autofix import (
    AUTOFIX_STATUS_CONFLICT,
    AUTOFIX_STATUS_FIXED,
    AUTOFIX_STATUS_NOTHING_TO_FIX,
)
from rag_backend.domain.constants.carousel_workflow import PERSONA_SCORE_OVERALL_KEY
from rag_backend.domain.constants.persona import (
    KEY_VOICE_SUGGESTIONS,
    PERSON_TEXT_KEY,
    PERSONA_SCORE_PART_KEYS,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_PERSONAL_V1
from rag_backend.domain.constants.slide_fix import (
    LOG_SLIDE_FIX_APPLIED,
    LOG_SLIDE_FIX_CONFLICT,
    LOG_SLIDE_FIX_NOOP,
    PERSONA_SCORE_RESCORE_PENDING_KEY,
    PERSONA_SCORE_SLIDE_KEY,
    PERSONA_SCORE_UNSCORED_TICKS_KEY,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_PERSONA_SCORES,
)
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.protocols.repositories import CarouselRepository
from rag_backend.domain.run_work import WORK_REWRITING, RunWork, tell_work

logger = structlog.get_logger()


@dataclass(frozen=True)
class SlideFixDeps:
    """One session's collaborators. The editorial facade builds them."""

    db: AsyncSession
    repo: CarouselRepository
    workflow: WorkflowStateStore | None
    tools: SlideFixTools
    settings: SlideFixSettings


_PENDING_KEYS = (PERSONA_SCORE_RESCORE_PENDING_KEY, PERSONA_SCORE_UNSCORED_TICKS_KEY)


def _score_entry(previous: object, result: SlideFixResult) -> dict[str, object]:
    """Build the slide's new entry; an unjudged copy is marked for a re-score.

    The mark of a person's text stays only while the slide has its words. A new score
    has no part scores, so the old ones stay only with the text they judged.
    """
    detail = dict(previous) if isinstance(previous, Mapping) else {}
    text = voice_text(result.record)
    if not says_person_text(detail, text):
        detail.pop(PERSON_TEXT_KEY, None)
    if result.unscored_ticks > 0:
        return {
            **detail,
            PERSONA_SCORE_OVERALL_KEY: result.score,
            PERSONA_SCORE_RESCORE_PENDING_KEY: True,
            PERSONA_SCORE_UNSCORED_TICKS_KEY: result.unscored_ticks,
        }
    same_text = detail.get(VOICE_TEXT_FINGERPRINT_KEY) == text_fingerprint(text)
    dropped = _PENDING_KEYS if same_text else (*_PENDING_KEYS, *PERSONA_SCORE_PART_KEYS)
    kept = {key: value for key, value in detail.items() if key not in dropped}
    return {**kept, PERSONA_SCORE_OVERALL_KEY: result.score}


def _scores_patch(
    state: Mapping[str, object],
    fixed: list[SlideFixResult],
    notes: VoiceNotes | None,
) -> dict[str, object] | None:
    raw = state.get(STATE_FIELD_PERSONA_SCORES)
    if not isinstance(raw, Mapping) or not raw:
        return None
    scores: dict[str, object] = dict(raw)
    for result in fixed:
        if result.score is None:
            continue
        key = PERSONA_SCORE_SLIDE_KEY.format(index=result.slide_index)
        entry = _score_entry(scores.get(key), result)
        if notes is not None:
            text = voice_text(result.record)
            entry[KEY_VOICE_SUGGESTIONS] = list(notes.of(text))
            if result.unscored_ticks == 0:
                entry[VOICE_TEXT_FINGERPRINT_KEY] = text_fingerprint(text)
        scores[key] = entry
    return scores


def fix_patch(
    state: Mapping[str, object],
    fixed: list[SlideFixResult],
    notes: VoiceNotes | None = None,
) -> dict[str, object]:
    """The checkpoint patch: the reviewer-edit updates plus the new scores.

    With ``notes`` a new score takes the judge's notes on the new copy.
    """
    updates = apply_localized_slide_edits(state, [result.record for result in fixed])
    scores = _scores_patch(state, fixed, notes)
    if scores is not None:
        updates[STATE_FIELD_PERSONA_SCORES] = scores
    return updates


def _kept(results: tuple[SlideFixResult, ...]) -> list[SlideFixResult]:
    """The slides to write: fixed ones and unfixed ones whose best copy improved."""
    return [result for result in results if result.fixed or result.improved]


def _with_source(
    target: SlideTarget, state: Mapping[str, object], prompts: PromptScope
) -> SlideTarget:
    """``target`` with what it may say: the source it cites, or its approved plan.

    Only the prompt of the added personal modes was written for a plan.
    """
    if prompts.mode_pack == PROMPT_PACK_PERSONAL_V1:
        return replace(target, source=planned_facts(state, target.slide_index))
    return replace(target, source=slide_source(state, target.record))


def _deadline(seconds: float | None) -> float | None:
    """When the deck's fix must end, on the event loop's clock."""
    return None if seconds is None else asyncio.get_running_loop().time() + seconds


async def gate_selection(request: AutofixSourceRequest, phase: str) -> TargetSelection:
    """What a fix of this gate would work on; no model is asked."""
    source = await load_gate_source(request)
    if source is None or source.state is None:
        return TargetSelection(targets=(), unfixable_rules=())
    return _selection(source, phase, SlideFixSettings().voice_floor)


def _selection(
    source: AutofixSource, phase: str, voice_floor: float
) -> TargetSelection:
    return select_targets(
        TargetQuery(
            records=source.records,
            state=cast(Mapping[str, object], source.state),
            policy_version=source.policy_version,
            phase=phase,
            voice_floor=voice_floor,
        )
    )


class SlideFixService:
    """Fix, persist and report the failing slides of one carousel gate."""

    def __init__(self, deps: SlideFixDeps) -> None:
        self._deps = deps

    async def fix(self, command: SlideFixCommand) -> SlideFixOutcome:
        """Fix what can be fixed; report every slide that is still failing."""
        source = await load_gate_source(
            AutofixSourceRequest(
                repo=self._deps.repo,
                project_id=command.project_id,
                workflow=self._deps.workflow,
            )
        )
        if source is None or source.state is None:
            return SlideFixOutcome(status=AUTOFIX_STATUS_NOTHING_TO_FIX)
        selection = _selection(source, command.phase, self._deps.settings.voice_floor)
        results = await self._run(source, selection)
        if not _kept(results):
            logger.info(LOG_SLIDE_FIX_NOOP, project_id=command.project_id)
            return SlideFixOutcome(
                status=AUTOFIX_STATUS_NOTHING_TO_FIX,
                results=results,
                unfixable_rules=selection.unfixable_rules,
            )
        return await self._persist(command, source, (results, selection))

    async def _run(
        self, source: AutofixSource, selection: TargetSelection
    ) -> tuple[SlideFixResult, ...]:
        state = cast(Mapping[str, object], source.state)
        self._recall_notes(state, selection)
        context = LoopContext(
            deck=DeckContext(
                records=source.records,
                policy_version=source.policy_version,
                autofix=source.context,
                scored=bool(slide_scores(state)),
                state=state,
            ),
            tools=self._deps.tools,
            settings=self._deps.settings,
            deadline=_deadline(self._deps.settings.seconds),
        )
        factories = [
            partial(
                fix_slide, _with_source(target, state, context.tools.prompts), context
            )
            for target in selection.targets
        ]
        numbers = tuple(target.slide_index for target in selection.targets)
        if numbers:
            await tell_work(RunWork(WORK_REWRITING, slides=numbers))
        results = await gather_bounded(factories, self._deps.settings.concurrency)
        return tuple(results)

    def _recall_notes(
        self, state: Mapping[str, object], selection: TargetSelection
    ) -> None:
        """Start from the notes stored with the scores that hold the slides."""
        notes = self._deps.tools.notes
        scores = state.get(STATE_FIELD_PERSONA_SCORES)
        if notes is None or not isinstance(scores, Mapping):
            return
        for target in selection.targets:
            key = PERSONA_SCORE_SLIDE_KEY.format(index=target.slide_index)
            entry = scores.get(key)
            if isinstance(entry, Mapping) and target.unscored_ticks == 0:
                notes.remember(
                    voice_text(target.record), entry.get(KEY_VOICE_SUGGESTIONS)
                )

    async def _persist(
        self,
        command: SlideFixCommand,
        source: AutofixSource,
        found: tuple[tuple[SlideFixResult, ...], TargetSelection],
    ) -> SlideFixOutcome:
        results, selection = found
        fixed = [result for result in results if result.fixed]
        state = cast(Mapping[str, object], source.state)
        updates = fix_patch(state, _kept(results), self._deps.tools.notes)
        target = LockedWrite(
            project_id=command.project_id, expected_version=command.expected_version
        )
        try:
            await write_locked(
                self._deps.db, target, lambda: self._write(command.project_id, updates)
            )
        except AutofixConflictError:
            logger.info(LOG_SLIDE_FIX_CONFLICT, project_id=command.project_id)
            return SlideFixOutcome(status=AUTOFIX_STATUS_CONFLICT)
        logger.info(
            LOG_SLIDE_FIX_APPLIED,
            project_id=command.project_id,
            slides=[result.slide_index for result in fixed],
            unscored=[result.slide_index for result in fixed if result.unscored_ticks],
            still_failing=[
                result.slide_index for result in results if not result.fixed
            ],
            improved=[result.slide_index for result in results if result.improved],
        )
        return SlideFixOutcome(
            status=AUTOFIX_STATUS_FIXED,
            results=results,
            unfixable_rules=selection.unfixable_rules,
        )

    async def _write(self, project_id: str, updates: dict[str, object]) -> None:
        await sync_rows_to_localized(self._deps.db, project_id, updates)
        await self._deps.db.commit()
        workflow = cast(WorkflowStateStore, self._deps.workflow)
        await workflow.update_workflow_state(project_id, updates)


__all__ = ["SlideFixDeps", "SlideFixService", "fix_patch", "gate_selection"]
