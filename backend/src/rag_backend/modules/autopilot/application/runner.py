"""Drive one autopilot run one step per tick.

The session is already bound on the injected ports. ``tick`` takes no
database argument so this module stays free of SQLAlchemy. The worker
adapter in ``bootstrap`` opens the session and calls ``tick``.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import datetime

import structlog

from rag_backend.modules.autopilot.application.feedback import gate_feedback
from rag_backend.modules.autopilot.application.gate_read import (
    GateRead,
    escalation_command,
    ready_notice,
)
from rag_backend.modules.autopilot.application.gate_repair import (
    GateRepairDependencies,
    GateRepairStep,
)
from rag_backend.modules.autopilot.application.rework_step import (
    ReworkDependencies,
    ReworkStep,
)
from rag_backend.modules.autopilot.application.run_recovery import (
    RecoveryDependencies,
    RunRecovery,
)
from rag_backend.modules.autopilot.application.run_spec import (
    project_spec,
    spec_refusal,
    with_inputs,
)
from rag_backend.modules.autopilot.application.runner_deps import RunnerDependencies
from rag_backend.modules.autopilot.constants import (
    GATE_FINAL_REVIEW,
    GATE_RESEARCH,
    LOG_RUNNER,
    MAX_START_ATTEMPTS,
    REASON_EDITS_WAITING,
    REASON_GENERATING,
    REASON_OWNER_UNCONFIGURED,
    REASON_PROJECT_MISSING,
    REASON_READY,
    REASON_REVISION_CAP,
    REASON_START_FAILED,
    REASON_TOPIC_MISSING,
    RUN_SCAN_LIMIT,
)
from rag_backend.modules.autopilot.domain.cover_autostart import cover_at_gate
from rag_backend.modules.autopilot.domain.cover_hold import hold_active
from rag_backend.modules.autopilot.domain.gate import (
    AttachProjectCommand,
    GateAction,
    ProjectSpec,
    RedriveCommand,
    ResumeCommand,
    ResumeStatus,
    StartAttemptCommand,
    StartCommand,
    StartStatus,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TopicCandidate,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.policy import decide
from rag_backend.modules.autopilot.domain.ports import (
    AutopilotRunRepository,
)
from rag_backend.modules.autopilot.domain.publish import RunListQuery
from rag_backend.modules.autopilot.domain.thesis import needs_thesis
from rag_backend.modules.autopilot.notify_constants import (
    REASON_NOTIFIER_UNCONFIGURED,
)
from rag_backend.modules.autopilot.parked_constants import (
    LOG_RUNNER_REDRIVE,
    REASON_ENGINE_PARKED,
)
from rag_backend.modules.autopilot.pov_constants import REASON_THESIS_REQUESTED
from rag_backend.modules.editorial.public import (
    REVIEW_ACTION_APPROVE,
    REVIEW_ACTION_REVISE,
)

logger = structlog.get_logger()

_ACTIVE: tuple[AutopilotRunState, ...] = (
    AutopilotRunState.GENERATING,
    AutopilotRunState.REWORKING,
    AutopilotRunState.QUEUED,
)

_Step = GateRead


class AutopilotRunner:
    """Advance at most one run: start, one gate, or hand off to the owner."""

    def __init__(self, deps: RunnerDependencies) -> None:
        self._deps = deps
        self._recovery = RunRecovery(_recovery_deps(deps))
        self._rework = ReworkStep(
            ReworkDependencies(
                runs=deps.runs,
                editorial=deps.editorial,
                recovery=deps.recovery,
                escalations=self._recovery,
                autofix=deps.autofix,
                covers=deps.covers,
                saved_covers=deps.saved_covers,
                cover_switch=deps.cover_switch,
                clock=deps.clock,
            )
        )
        self._repair = GateRepairStep(
            GateRepairDependencies(
                editorial=deps.editorial,
                repairer=deps.gate_repair,
                fixer=deps.slide_fix,
            )
        )

    async def tick(self) -> int:
        """Sweep expiries and fixed escalations, then step at most one run."""
        swept = await self.sweep()
        run = await _first_run(self._deps.runs, self._deps.clock.now())
        if run is None:
            return swept
        return swept + await self.step(run)

    async def sweep(self) -> int:
        """Expire stale reviews, close or wake escalations."""
        return await self._recovery.sweep()

    async def step(self, run: AutopilotRun) -> int:
        """Advance one run: start, one gate, or hand off to the owner.

        An engine error the driver did not classify ends that run with a reason
        and never propagates, unless ``retryable`` claims it: then the session is
        rolled back and the error raised, for the generation queue to retry.
        """
        try:
            return await self._step(run)
        except Exception as exc:
            if self._deps.retryable(exc):
                await self._deps.recovery.rollback()
                raise
            return await self._recovery.contain(run, exc)

    async def park(self, run: AutopilotRun, reason: str) -> None:
        """End an active run the way an engine error does, with ``reason``."""
        await self._recovery.park(run, reason)

    async def _step(self, run: AutopilotRun) -> int:
        if run.state is AutopilotRunState.QUEUED:
            return await self._tick_queued(run)
        reworked = await self._rework.try_apply(run)
        if reworked is not None:
            return reworked
        return await self._tick_active(run)

    async def _tick_queued(self, run: AutopilotRun) -> int:
        """Start a queued run; a POV run awaits its thesis; no topic/photo fails."""
        if not self._deps.owner_user_id.strip():
            await self._move(run, AutopilotRunState.FAILED, REASON_OWNER_UNCONFIGURED)
            return 1
        topic = await self._deps.topics.get_topic(run.topic_candidate_id)
        if topic is not None and needs_thesis(run, topic):
            await self._move(
                run, AutopilotRunState.AWAITING_THESIS, REASON_THESIS_REQUESTED
            )
            return 1
        spec = await self._spec(run, topic)
        refusal = spec_refusal(spec)
        if spec is None or refusal is not None:
            failed = refusal or REASON_TOPIC_MISSING
            await self._move(run, AutopilotRunState.FAILED, failed)
            return 1
        project_id = await self._project_id(run, spec)
        if project_id is None:
            return 0
        return await self._start(run, spec, project_id)

    async def _tick_active(self, run: AutopilotRun) -> int:
        project_id = run.carousel_project_id
        if project_id is None:
            await self._move(run, AutopilotRunState.FAILED, REASON_PROJECT_MISSING)
            return 1
        snapshot = await self._deps.editorial.read_gate(project_id)
        read = GateRead(run=run, snapshot=snapshot, decision=decide(snapshot))
        step = await self._repair.apply(read)
        if step is None:
            return 1
        return await self._apply(step)

    async def _start(
        self,
        run: AutopilotRun,
        spec: ProjectSpec,
        project_id: str,
    ) -> int:
        command = StartCommand(project_id=project_id, spec=spec, phase=GATE_RESEARCH)
        status = await self._deps.editorial.start(command)
        if status is StartStatus.PROVIDER_OUTAGE:
            await self._count_start_failure(run)
            return 1
        if not spec.finds_cover:
            await self._auto_cover(project_id)
        await self._move(run, AutopilotRunState.GENERATING, REASON_GENERATING)
        return 1

    async def _auto_cover(self, project_id: str) -> None:
        """The consent-gated cover step; the editorial helper dedups per carousel."""
        if self._deps.auto_cover is None:
            return
        try:
            await self._deps.auto_cover.start_cover(project_id)
        except Exception:
            logger.exception(LOG_RUNNER, action="auto_cover", project_id=project_id)

    async def _apply(self, step: _Step) -> int:
        handlers: dict[GateAction, Callable[[_Step], Awaitable[int]]] = {
            GateAction.WAIT: self._wait,
            GateAction.STOP: self._stop,
            GateAction.ESCALATE: self._escalate,
            GateAction.REVISE: self._revise,
            GateAction.APPROVE: self._approve,
            GateAction.REDRIVE: self._redrive,
        }
        return await handlers[step.decision.action](step)

    async def _wait(self, step: _Step) -> int:
        logger.info(
            LOG_RUNNER,
            run_id=str(step.run.run_id),
            action=GateAction.WAIT.value,
            owner_set=bool(self._deps.owner_user_id.strip()),
        )
        return 0

    async def _stop(self, step: _Step) -> int:
        if not self._deps.notifier_configured:
            await self._escalate_at(step, REASON_NOTIFIER_UNCONFIGURED)
            return 1
        moved = await self._move(
            step.run,
            AutopilotRunState.AWAITING_OWNER,
            REASON_READY,
        )
        project_id = step.run.carousel_project_id
        if moved and project_id is not None:
            await self._deps.notices.notify_ready(ready_notice(step, project_id))
        return 1

    async def _escalate(self, step: _Step) -> int:
        await self._escalate_at(step, step.decision.reason)
        return 1

    async def _escalate_at(self, step: _Step, reason: str) -> None:
        """Escalate at ``step``; ``detail`` lists the slides the model fix dropped."""
        command = escalation_command(step, reason)
        if await self._deps.runs.transition(command):
            await self._recovery.mark(step.run, step.snapshot.lock_version)

    async def _revise(self, step: _Step) -> int:
        if step.snapshot.phase == GATE_FINAL_REVIEW:
            return await self._stop(step)
        feedback = gate_feedback(step.snapshot, step.decision.reason)
        return await self._resume(step, REVIEW_ACTION_REVISE, feedback)

    async def _approve(self, step: _Step) -> int:
        if step.snapshot.phase == GATE_FINAL_REVIEW:
            return await self._stop(step)
        return await self._resume(step, REVIEW_ACTION_APPROVE, "")

    async def _resume(self, step: _Step, action: str, feedback: str) -> int:
        project_id = step.run.carousel_project_id or ""
        if await cover_at_gate(self._deps.cover_apply, project_id):
            return 1
        result = await self._deps.editorial.resume(
            ResumeCommand(
                project_id=project_id,
                action=action,
                expected_version=step.snapshot.lock_version,
                feedback=feedback,
                phase=step.snapshot.phase,
            )
        )
        if result.status is ResumeStatus.REVISION_CAP:
            await self._escalate_at(step, REASON_REVISION_CAP)
        if result.status is ResumeStatus.EDITS_WAITING:
            await self._escalate_at(step, REASON_EDITS_WAITING)
        return 1

    async def _redrive(self, step: _Step) -> int:
        """Re-run a parked phase once; escalate when nothing is parked.

        A re-drive that fails marks the carousel ``failed``, and the next
        tick escalates it, so a parked workflow is never retried silently.
        """
        project_id = step.run.carousel_project_id or ""
        logger.warning(
            LOG_RUNNER_REDRIVE,
            run_id=str(step.run.run_id),
            project_id=project_id,
            phase=step.snapshot.phase,
            phase_status=step.snapshot.phase_status,
        )
        result = await self._deps.editorial.redrive(
            RedriveCommand(
                project_id=project_id,
                expected_version=step.snapshot.lock_version,
                phase=step.snapshot.phase,
            )
        )
        if result.status is ResumeStatus.NOT_PARKED:
            await self._escalate_at(step, REASON_ENGINE_PARKED)
        return 1

    async def _spec(
        self, run: AutopilotRun, topic: TopicCandidate | None
    ) -> ProjectSpec | None:
        """Build the run's spec with its cover; None there keeps the default slide 1."""
        if topic is None:
            return None
        spec = project_spec(run, topic, self._deps.owner_user_id)
        spec = await with_inputs(spec, self._deps.inputs)
        if self._deps.covers is None:
            return spec
        return replace(spec, cover=await self._deps.covers.chosen_cover(run))

    async def _project_id(self, run: AutopilotRun, spec: ProjectSpec) -> str | None:
        if run.carousel_project_id is not None:
            return run.carousel_project_id
        if self._deps.spacing is not None and await self._deps.spacing.holds(run):
            return None
        project_id = await self._deps.editorial.create_project(spec)
        attached = await self._deps.runs.attach_project(
            AttachProjectCommand(run_id=run.run_id, project_id=project_id)
        )
        if not attached:
            return None
        return project_id

    async def _count_start_failure(self, run: AutopilotRun) -> None:
        attempts = run.start_attempts + 1
        await self._deps.runs.note_start_attempt(
            StartAttemptCommand(
                run_id=run.run_id,
                attempts=attempts,
                reason=REASON_START_FAILED,
            )
        )
        if attempts >= MAX_START_ATTEMPTS:
            await self._move(run, AutopilotRunState.FAILED, REASON_START_FAILED)

    async def _move(
        self,
        run: AutopilotRun,
        new: AutopilotRunState,
        reason: str,
    ) -> bool:
        return await self._deps.runs.transition(
            TransitionCommand.moving(run, new, reason)
        )


def _recovery_deps(deps: RunnerDependencies) -> RecoveryDependencies:
    return RecoveryDependencies(
        runs=deps.runs,
        editorial=deps.editorial,
        notices=deps.notices,
        recovery=deps.recovery,
        clock=deps.clock,
        notifier_configured=deps.notifier_configured,
        carousels=deps.carousels,
    )


async def _first_run(
    runs: AutopilotRunRepository, now: datetime
) -> AutopilotRun | None:
    """The oldest active run, skipping one a website cover switch holds."""
    for state in _ACTIVE:
        query = RunListQuery(state=state, limit=RUN_SCAN_LIMIT)
        found = [r for r in await runs.list_by_state(query) if not hold_active(r, now)]
        if found:
            return found[0]
    return None


__all__ = ["AutopilotRunner", "RunnerDependencies"]
