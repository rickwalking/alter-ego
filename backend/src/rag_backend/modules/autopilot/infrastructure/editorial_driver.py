"""Drive the editorial facade in-process.

Creates the carousel, starts the workflow, reads the gate, and resumes
approve or revise. Provider 429/503 become a status. A lock conflict
does not call resume a second time.

Approve, revise, and re-drive run through the editorial
``run_automation_phase`` facade operation, the same run-owned path as the
HTTP resume. The tick commits the lock bump and the ``in_progress`` flip
before the phase runs, so no transaction is held across LLM work, and the
row carries ``run_started_at`` and a live heartbeat while the phase runs.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants import IMAGE_MODEL_OPENAI
from rag_backend.domain.constants.carousel import CAROUSEL_DEFAULT_SLIDES_CONFIG
from rag_backend.domain.constants.carousel_cta import DEFAULT_CTA_GOAL
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_STATUS_AWAITING_HUMAN,
    REVIEW_ACTION_APPROVE,
    STRUCTURED_FEEDBACK_TARGET_PHASE_KEY,
)
from rag_backend.domain.constants.content_feedback import (
    FEEDBACK_SOURCE_AUTOPILOT,
    STRUCTURED_FEEDBACK_SOURCE_KEY,
)
from rag_backend.infrastructure.monitoring_langfuse import (
    WorkflowTraceScope,
    workflow_trace_scope,
)
from rag_backend.modules.autopilot.constants import (
    AGENT_NAME_AUTOPILOT,
    CONTENT_TYPE_CAROUSEL,
    FIELD_CURRENT_PHASE,
    FIELD_IMAGE_ASSETS,
    FIELD_PHASE_STATUS,
    GATE_FINAL_REVIEW,
    GATE_IMAGES,
    LANGUAGE_PT_BR,
    PHASE_STATUS_FAILED,
    PHASE_STATUS_IN_PROGRESS,
    REVIEWER_UNSET,
)
from rag_backend.modules.autopilot.domain.carousel_defaults import rotated_theme
from rag_backend.modules.autopilot.domain.gate import (
    GateSnapshot,
    ImageFact,
    ProjectSpec,
    RedriveCommand,
    ResumeCommand,
    ResumeResult,
    ResumeStatus,
    SnapshotParts,
    StartCommand,
    StartStatus,
)
from rag_backend.modules.autopilot.domain.parked import (
    GateStatusInput,
    RowRun,
    reconcile_gate_status,
)
from rag_backend.modules.autopilot.domain.ports import Clock
from rag_backend.modules.autopilot.domain.render_wait import render_facts
from rag_backend.modules.autopilot.domain.snapshot import assemble_snapshot
from rag_backend.modules.autopilot.infrastructure.jpeg_size import jpeg_size
from rag_backend.modules.autopilot.infrastructure.pov_project import (
    policy_version_for,
    pov_fields_for,
    start_input_for,
)
from rag_backend.modules.autopilot.infrastructure.quote_gate import quote_violations
from rag_backend.modules.autopilot.infrastructure.resume_refusals import (
    final_approve_refusal,
    resume_status,
)
from rag_backend.modules.autopilot.parked_constants import PARKED_GRACE_SECONDS
from rag_backend.modules.business_profile import (
    stamp_deployed_profile,
)
from rag_backend.modules.editorial.public import (
    AutomationRun,
    CarouselAutomationAcl,
    CarouselProject,
    CarouselProjectWriteOwner,
    EditorialWorkflowEngine,
    EditorialWorkflowHandlers,
    LegacyCarouselAcl,
    RunHeartbeat,
    StartWorkflowCommand,
    WorkflowEngine,
    WorkflowStateView,
    content_approve_blocker,
    is_provider_outage,
    redrive_automation_phase,
    run_automation_phase,
    slides_in_own_words,
)
from rag_backend.modules.generation_queue.public import projects_with_active_runs
from rag_backend.modules.slide_editor.public import EditorStage, has_open_edits

EngineFactory = Callable[[], EditorialWorkflowEngine]
_EDITABLE = frozenset({GATE_IMAGES, GATE_FINAL_REVIEW})
_EDITABLE_STAGES = frozenset({EditorStage.PICTURES, EditorStage.FINISHED})


@dataclass(frozen=True, kw_only=True)
class EditorialDriverConfig:
    """Session-scoped collaborators for one worker tick."""

    session: AsyncSession
    engine_factory: EngineFactory
    clock: Clock
    stale_after_seconds: int


class InProcessEditorialDriver:
    """EditorialDriver backed by the editorial public facade."""

    def __init__(self, config: EditorialDriverConfig) -> None:
        self._config = config
        self._acl = CarouselAutomationAcl(config.session)

    async def create_project(self, spec: ProjectSpec) -> str:
        """Insert a private pt-BR carousel owned by the autopilot user.

        OpenAI images, the scout's preset, and its
        image guidance (or the template) as the project's visual direction.
        The pipeline's default 7-slide config, the count the editorial
        pipeline actually builds.
        A POV spec creates a "Ponto de Vista" carousel from the
        owner-confirmed thesis (pov_hook_v1, follow CTA). PR #106 review: with
        the scout's format and slide count, the slide-1 photo (staged by the
        editorial ACL) and the autopilot persona.
        The palette rotates per São Paulo day (``rotated_theme``). The id comes
        from the run: when a re-delivered start finds that carousel, it is reused.
        """
        if spec.project_id and await self._acl.heartbeat(spec.project_id) is not None:
            return spec.project_id
        project = CarouselProject(
            topic=spec.topic,
            audience=spec.audience,
            niche=spec.niche,
            slides_config=CAROUSEL_DEFAULT_SLIDES_CONFIG,
            language=LANGUAGE_PT_BR,
            generate_images=True,
            image_model=IMAGE_MODEL_OPENAI,
            image_style=spec.image_style,
            theme=rotated_theme(self._config.clock.now()),
            custom_visual_details=spec.image_guidance or None,
            owner_id=spec.owner_user_id or None,
            presentation_policy_version=policy_version_for(spec),
            content_mode=spec.content_mode,
            cta_goal=DEFAULT_CTA_GOAL,
            slide_cover=spec.cover,
            **pov_fields_for(spec),
        )
        if spec.project_id:
            project.id = UUID(spec.project_id)
        stamp_deployed_profile(project)
        return await self._acl.create_project(project)

    async def start(self, command: StartCommand) -> StartStatus:
        """Start the workflow; its phase traces carry the autopilot agent."""
        engine = self._config.engine_factory()
        workflow = StartWorkflowCommand(
            project_id=command.project_id,
            workflow_input=await self._acl.start_input(start_input_for(command.spec)),
        )
        try:
            with workflow_trace_scope(_trace_scope(command.project_id)):
                handlers = _handlers(self._config.session)
                await handlers.start(_as_engine(engine), workflow)
        except Exception as exc:
            status = _start_status(exc)
            if status is None:
                raise
            await self._config.session.rollback()
            return status
        return StartStatus.STARTED

    async def read_gate(self, project_id: str) -> GateSnapshot:
        """Load workflow state and measure image files. No resume.

        The status comes from the checkpoint reconciled with the row,
        so a run in flight waits and a parked workflow is flagged.
        """
        engine = self._config.engine_factory()
        view = await _handlers(self._config.session).get_state(
            _as_engine(engine),
            project_id,
        )
        state = _state_of(view)
        lock_version = view.lock_version if view is not None else 1
        beat = await self._acl.heartbeat(project_id)
        gate = reconcile_gate_status(
            GateStatusInput(
                engine_phase=str(state.get(FIELD_CURRENT_PHASE, "")),
                engine_status=str(state.get(FIELD_PHASE_STATUS, "")),
                row=self._row_run(beat),
                grace_seconds=PARKED_GRACE_SECONDS,
                node_pending=await engine.is_parked_before_node(project_id),
            )
        )
        state[FIELD_PHASE_STATUS] = gate.phase_status
        render = render_facts(
            await self._acl.render_pending_since(project_id),
            self._config.clock.now(),
            beat.heartbeat_at if beat is not None else None,
        )
        return assemble_snapshot(
            SnapshotParts(
                state=state,
                images=_images(state.get(FIELD_IMAGE_ASSETS)),
                slides_total=await self._slides_total(project_id),
                lock_version=lock_version,
                stale=await self._is_stale_unqueued(project_id, beat),
                engine_blocker=content_approve_blocker(state) or "",
                parked=gate.parked,
                parked_overdue=gate.parked_overdue,
                hero_images_total=await self._acl.hero_image_total(project_id),
                pov=await self._acl.is_pov(project_id),
                quote_violations=await quote_violations(self._acl, project_id, state),
                render_pending=render.pending,
                render_overdue=render.overdue,
                own_words=slides_in_own_words(state),
            )
        )

    async def resume(self, command: ResumeCommand) -> ResumeResult:
        """Approve or revise once through the run-owned editorial path.

        A final approval that ran may leave the carousel at its review, held by its
        scores: that is not an approval, and nothing may be published on it.
        """
        is_final = (command.phase, command.action) == (
            GATE_FINAL_REVIEW,
            REVIEW_ACTION_APPROVE,
        )
        refusal = await self._refusal(command, is_final=is_final)
        if refusal is not None:
            return ResumeResult(status=refusal)
        result = await self._run(
            run_automation_phase,
            AutomationRun(
                engine=self._config.engine_factory(),
                session=self._config.session,
                project_id=command.project_id,
                expected_version=command.expected_version,
                action=command.action,
                reviewer_id=REVIEWER_UNSET,
                feedback=command.feedback,
                structured_feedback=_structured_feedback(command),
            ),
        )
        if not is_final or result.status is not ResumeStatus.APPLIED:
            return result
        gate = await self.read_gate(command.project_id)
        waits = (gate.phase, gate.phase_status) == (
            GATE_FINAL_REVIEW,
            PHASE_STATUS_AWAITING_HUMAN,
        )
        return ResumeResult(status=ResumeStatus.REVIEW_HELD) if waits else result

    async def final_refusal(self, project_id: str) -> ResumeStatus | None:
        """Why an approval of the final review would be refused now; changes nothing."""
        command = ResumeCommand(
            project_id=project_id,
            action=REVIEW_ACTION_APPROVE,
            expected_version=0,
            feedback="",
            phase=GATE_FINAL_REVIEW,
        )
        return await self._refusal(command, is_final=True)

    async def _refusal(
        self, command: ResumeCommand, *, is_final: bool
    ) -> ResumeStatus | None:
        """What stops this decision before its run starts, or None."""
        if await self._leaves_edits_out(command):
            return ResumeStatus.EDITS_WAITING
        if not is_final:
            return None
        run = AutomationRun(
            engine=self._config.engine_factory(),
            session=self._config.session,
            project_id=command.project_id,
            expected_version=command.expected_version,
            action=command.action,
        )
        return await final_approve_refusal(run)

    async def _leaves_edits_out(self, command: ResumeCommand) -> bool:
        """Whether an approve would pass over changes saved in the slide editor."""
        if command.action != REVIEW_ACTION_APPROVE or command.phase not in _EDITABLE:
            return False
        return await has_open_edits(
            self._config.session,
            self._config.engine_factory(),
            (command.project_id, _EDITABLE_STAGES),
        )

    async def redrive(self, command: RedriveCommand) -> ResumeResult:
        """Re-run a parked pending node once. No review is sent."""
        return await self._run(
            redrive_automation_phase,
            AutomationRun(
                engine=self._config.engine_factory(),
                session=self._config.session,
                project_id=command.project_id,
                expected_version=command.expected_version,
                action="",
            ),
        )

    async def _run(
        self,
        operation: Callable[[AutomationRun], Awaitable[None]],
        run: AutomationRun,
    ) -> ResumeResult:
        """Run one facade operation; map the refusals it raises to a status.

        Refusals are raised before the run start is committed, so the tick
        transaction holds nothing of the run. A failure inside the phase is not
        raised: the run wrapper marked the row ``failed`` and the next read
        escalates it.
        """
        try:
            with workflow_trace_scope(_trace_scope(run.project_id)):
                await operation(run)
        except Exception as exc:
            status = resume_status(exc)
            if status is None:
                raise
            if status is ResumeStatus.PROVIDER_OUTAGE:
                await self._config.session.rollback()
            return ResumeResult(status=status)
        return ResumeResult(status=ResumeStatus.APPLIED)

    def _row_run(self, beat: RunHeartbeat | None) -> RowRun | None:
        if beat is None:
            return None
        idle: float | None = None
        if beat.updated_at is not None:
            elapsed = self._config.clock.now() - _aware(beat.updated_at)
            idle = elapsed.total_seconds()
        return RowRun(phase_status=beat.phase_status, idle_seconds=idle)

    async def _slides_total(self, project_id: str) -> int:
        return await self._acl.slide_total(project_id)

    async def _is_stale_unqueued(
        self, project_id: str, beat: RunHeartbeat | None
    ) -> bool:
        """Stale, and no generation run owns the project.

        A run waiting in the generation queue behind a long job has no heartbeat
        until its job starts; it is waiting, not stale. A drive whose worker died
        is recovered by its own job's re-pick, not escalated as ``run_stale``.
        """
        if not self._is_stale(beat):
            return False
        owned = await projects_with_active_runs(self._config.session, [project_id])
        return project_id not in owned

    def _is_stale(self, beat: RunHeartbeat | None) -> bool:
        if beat is None or beat.heartbeat_at is None:
            return False
        if beat.phase_status != PHASE_STATUS_IN_PROGRESS:
            return False
        heartbeat = _aware(beat.heartbeat_at)
        limit = timedelta(seconds=self._config.stale_after_seconds)
        return self._config.clock.now() - heartbeat > limit


def _as_engine(engine: EditorialWorkflowEngine) -> WorkflowEngine:
    """The service is the engine. The protocol types ``db`` as object."""
    return cast(WorkflowEngine, engine)


def _handlers(session: AsyncSession) -> EditorialWorkflowHandlers:
    return EditorialWorkflowHandlers(_acl(session))


def _acl(session: AsyncSession) -> LegacyCarouselAcl:
    return LegacyCarouselAcl(session, CarouselProjectWriteOwner(session))


def _state_of(view: WorkflowStateView | None) -> dict[str, object]:
    if view is None:
        return {
            FIELD_CURRENT_PHASE: "",
            FIELD_PHASE_STATUS: PHASE_STATUS_FAILED,
        }
    return {str(key): value for key, value in view.state.items()}


def _structured_feedback(command: ResumeCommand) -> dict[str, object] | None:
    """Gate feedback is tagged so it is applied once and never re-fed."""
    structured: dict[str, object] = {}
    if command.target_phase:
        structured[STRUCTURED_FEEDBACK_TARGET_PHASE_KEY] = command.target_phase
    if command.feedback.strip():
        structured[STRUCTURED_FEEDBACK_SOURCE_KEY] = FEEDBACK_SOURCE_AUTOPILOT
    return structured or None


def _images(raw: object) -> tuple[ImageFact, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(_measure(str(path)) for path in raw if isinstance(path, str))


def _measure(path: str) -> ImageFact:
    file = Path(path)
    if not file.is_file():
        return ImageFact(present=False, is_jpeg=False, width=0, height=0)
    size = jpeg_size(file.read_bytes())
    if size is None:
        return ImageFact(present=True, is_jpeg=False, width=0, height=0)
    return ImageFact(present=True, is_jpeg=True, width=size.width, height=size.height)


def _trace_scope(project_id: str) -> WorkflowTraceScope:
    """The phase seams name the trace; the run adds the owner."""
    return WorkflowTraceScope(
        project_id=project_id,
        agent_name=AGENT_NAME_AUTOPILOT,
        content_type=CONTENT_TYPE_CAROUSEL,
    )


def _start_status(exc: BaseException) -> StartStatus | None:
    if not is_provider_outage(exc):
        return None
    return StartStatus.PROVIDER_OUTAGE


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value
