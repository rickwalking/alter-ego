"""Carousel workflow engine runtime."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import structlog
from langgraph.types import Command

from rag_backend.agents.carousel_content_park import parked_content_updates
from rag_backend.agents.carousel_outline_park import (
    has_no_outline_to_review,
    parked_outline_updates,
)
from rag_backend.agents.carousel_workflow_graph import (
    build_carousel_workflow_graph,
    needs_gate_reopen,
    undecided_gate_updates,
)
from rag_backend.agents.carousel_workflow_nodes import _CONFIG_ARTIFACT_RUNNER
from rag_backend.agents.harness.interrupts import iter_interrupt_values
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
    get_initial_carousel_state,
)
from rag_backend.domain.carousel_checkpoint_thread import checkpoint_thread_id
from rag_backend.domain.constants.carousel_workflow import (
    CAROUSEL_GRAPH_RECURSION_LIMIT,
    ERR_NOTHING_TO_REDRIVE,
    PHASE_APPROVED_HOLD,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_IN_PROGRESS,
    REVIEW_ACTION_REOPEN,
)
from rag_backend.domain.constants.content_feedback import (
    LOG_CONTENT_ARTIFACTS_PARKED,
)
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_CONTENT_GATE_VALIDATION,
)
from rag_backend.domain.models.carousel_run import ensure_checkpoint_commit_allowed

logger = structlog.get_logger()

_ACTION_KEY = "action"

_REVIEW_INTERRUPT_KEYS = (
    "outline",
    "slide_drafts",
    "image_assets",
    "design_applied",
    "persona_scores",
    "rubric_scores",
    STATE_FIELD_CONTENT_GATE_VALIDATION,
)

if TYPE_CHECKING:
    from rag_backend.application.services.carousel.phase_artifact_runner import (
        PhaseArtifactRunner,
    )


class CarouselWorkflowEngine:
    """Runs the editorial carousel workflow with LangGraph interrupts."""

    def __init__(
        self,
        checkpointer: object | None = None,
        artifact_runner: PhaseArtifactRunner | None = None,
    ) -> None:
        graph = build_carousel_workflow_graph()
        self._app = graph.compile(checkpointer=checkpointer)
        self._artifact_runner = artifact_runner

    def set_artifact_runner(self, artifact_runner: PhaseArtifactRunner | None) -> None:
        """Scope artifact generation to the current resume/request context."""
        self._artifact_runner = artifact_runner

    def _run_config(self, project_id: str) -> dict[str, object]:
        """Build the LangGraph run config for one project thread.

        The recursion limit bounds any self-routing loop to seconds.
        """
        configurable: dict[str, object] = {
            "thread_id": checkpoint_thread_id(project_id)
        }
        if self._artifact_runner is not None:
            configurable[_CONFIG_ARTIFACT_RUNNER] = self._artifact_runner
        return {
            "configurable": configurable,
            "recursion_limit": CAROUSEL_GRAPH_RECURSION_LIMIT,
        }

    @staticmethod
    def _merge_interrupt_review_payload(
        state: CarouselWorkflowState,
        snapshot: object,
    ) -> None:
        """Expose gate review artifacts stored on pending interrupts.

        Carousel-coupled (knows ``CarouselWorkflowState``), so it stays in the
        engine; the generic snapshot scan is the harness ``iter_interrupt_values``.
        """
        for payload in iter_interrupt_values(snapshot):
            findings = payload.get("findings")
            if (
                isinstance(findings, list)
                and findings
                and not state.get("research_findings")
            ):
                state["research_findings"] = findings
            for key in _REVIEW_INTERRUPT_KEYS:
                value = payload.get(key)
                if value is None:
                    continue
                if isinstance(value, (list, dict)) and not value:
                    continue
                if not state.get(key):
                    state[key] = value

    async def start(
        self,
        project_id: str,
        brief: dict[str, object] | None = None,
        **state_overrides: object,
    ) -> CarouselWorkflowState:
        """Start a new workflow run.

        Checkpoint commits are fenced against a reaped (stale-epoch) run before the
        graph is invoked.
        """
        await ensure_checkpoint_commit_allowed(project_id)
        initial = get_initial_carousel_state(project_id, brief)
        initial.update(state_overrides)
        result = await self._app.ainvoke(initial, config=self._run_config(project_id))
        return await self._park_reviewed_artifacts(project_id, result)

    async def resume(
        self,
        project_id: str,
        human_input: dict[str, object] | None = None,
    ) -> CarouselWorkflowState:
        """Resume a paused workflow after human review.

        A zombie run whose epoch was fenced by the reaper must not re-enter the graph
        and commit checkpoints.

        Corrupted-checkpoint recovery: when aupdate_state() ran without as_node, the
        pending interrupts may be cleared while the checkpoint still shows pending next
        nodes and an in_progress phase_status. Command(resume=payload) is then used
        instead of ainvoke(None) to deliver the human input directly.
        """
        await ensure_checkpoint_commit_allowed(project_id)
        config = self._run_config(project_id)
        payload = human_input or {}
        snapshot = await self._app.aget_state(config)
        if has_no_outline_to_review(snapshot):
            result = await self._app.ainvoke(None, config=config)
            return await self._park_reviewed_artifacts(project_id, result)
        if snapshot is not None:
            pending_next = getattr(snapshot, "next", ()) or ()
            pending_interrupts = getattr(snapshot, "interrupts", ()) or ()
            has_task_interrupt = any(
                getattr(task, "interrupts", ())
                for task in (getattr(snapshot, "tasks", ()) or ())
            )
            phase_status = str((snapshot.values or {}).get("phase_status", ""))
            if (
                pending_next
                and not pending_interrupts
                and not has_task_interrupt
                and phase_status == PHASE_STATUS_IN_PROGRESS
            ):
                result = await self._app.ainvoke(
                    Command(resume=payload),
                    config=config,
                )
                return await self._park_reviewed_artifacts(project_id, result)
        if snapshot is not None and needs_gate_reopen(snapshot):
            phase = str((snapshot.values or {}).get("current_phase", ""))
            result = await self._app.ainvoke(
                Command(goto=phase, resume=payload),
                config=config,
            )
            return await self._park_reviewed_artifacts(project_id, result)
        result = await self._app.ainvoke(
            Command(resume=payload),
            config=config,
        )
        return await self._park_reviewed_artifacts(project_id, result)

    async def continue_pending(self, project_id: str) -> CarouselWorkflowState:
        """Run the parked pending node again, with NO resume value.

        A run that died after its gate was approved leaves the checkpoint
        before the next node with no open interrupt. ``Command(resume=...)``
        there is a trap: the value is a null resume that the next gate's
        ``interrupt()`` consumes, so that gate is approved unreviewed.
        ``ainvoke(None)`` only re-runs the pending node, which then parks at
        its own gate.
        """
        await ensure_checkpoint_commit_allowed(project_id)
        config = self._run_config(project_id)
        snapshot = await self._app.aget_state(config)
        if not is_parked_before_node(snapshot):
            raise ValueError(ERR_NOTHING_TO_REDRIVE)
        result = await self._app.ainvoke(None, config=config)
        return await self._park_reviewed_artifacts(project_id, result)

    async def _park_reviewed_artifacts(
        self,
        project_id: str,
        result: object,
    ) -> CarouselWorkflowState:
        """Save the parked outline or content review's artifacts, then re-park.

        The checkpoint write drops the pending interrupt, so ``ainvoke(None)``
        replays the parked node: it finds the saved artifacts, reuses them (no LLM
        call) and opens the review interrupt again.

        Without a checkpointer nothing parks and nothing replays (in-memory runs).
        """
        if self._app.checkpointer is None:
            return cast(CarouselWorkflowState, result)
        config = self._run_config(project_id)
        snapshot = await self._app.aget_state(config)
        updates = parked_content_updates(snapshot) or parked_outline_updates(snapshot)
        if updates is None:
            return cast(CarouselWorkflowState, result)
        await self.update_state(project_id, updates)
        logger.info(
            LOG_CONTENT_ARTIFACTS_PARKED, project_id=project_id, keys=sorted(updates)
        )
        reparked = await self._app.ainvoke(None, config=config)
        return cast(CarouselWorkflowState, reparked)

    async def is_parked(self, project_id: str) -> bool:
        """True when :meth:`continue_pending` has a node to re-run."""
        snapshot = await self._app.aget_state(self._run_config(project_id))
        return is_parked_before_node(snapshot)

    async def update_state(
        self,
        project_id: str,
        values: dict[str, object],
        as_node: str | None = None,
    ) -> None:
        """Patch workflow state before resuming from an interrupt.

        Without ``as_node`` the write is made as the pending node of the checkpoint and
        leaves its review undecided. An approved carousel stays held: a write as its
        hold node would end the run, and nothing could send it back any more.

        Direct checkpoint patches are fenced against stale-epoch runs too.
        """
        await ensure_checkpoint_commit_allowed(project_id)
        config = self._run_config(project_id)
        if as_node is None:
            snapshot = await self._app.aget_state(config)
            if snapshot is not None:
                pending_next = getattr(snapshot, "next", ()) or ()
                if pending_next and str(pending_next[0]) != PHASE_APPROVED_HOLD:
                    as_node = str(pending_next[0])
                    values = {**undecided_gate_updates(as_node), **values}
        await self._app.aupdate_state(config, values, as_node=as_node)

    async def patch_parked_checkpoint(
        self,
        project_id: str,
        values: dict[str, object],
    ) -> bool:
        """Patch a parked/held checkpoint WITHOUT advancing the node.

        The completed-project slide edit converges the checkpoint (source-of-
        truth option (a)) on an approved-hold thread. Writes with
        ``as_node=None`` so the pending park (``snapshot.next``) is preserved:
        inferring ``as_node`` from ``snapshot.next[0]`` would treat the
        ``approved_hold`` node as complete and advance it to END, losing
        resumability (the documented ``as_node`` footgun). Returns ``True`` when
        a parked checkpoint existed and was patched; ``False`` for END-state or
        absent threads (the legacy projection-only fallback).

        The write starts a new checkpoint, and the open interrupt (a pending
        write of the old one) does not carry over: a carousel waiting at the
        final review would then report ``phase_status=approved`` and lose its
        publish-now button. A gate that was open is re-opened by replaying its
        node, which calls ``interrupt()`` before anything else.
        """
        await ensure_checkpoint_commit_allowed(project_id)
        config = self._run_config(project_id)
        snapshot = await self._app.aget_state(config)
        pending_next = (getattr(snapshot, "next", ()) or ()) if snapshot else ()
        if not pending_next:
            return False
        reopen_gate = _has_open_interrupt(snapshot) and (
            str(pending_next[0]) in _INTERRUPT_FIRST_GATES
        )
        await self._app.aupdate_state(config, values, as_node=None)
        if reopen_gate:
            await self._app.ainvoke(None, config=config)
        return True

    async def reopen_final_review(self, project_id: str) -> bool:
        """Send an approved carousel's graph back to the final-review interrupt.

        A thread parked at ``approved_hold`` is resumed (``reopen_review``): the
        approval is dropped in the graph state and ``final_review`` interrupts
        again, with no phase re-run. A thread already waiting at the final
        review (an earlier reopen whose row write never committed) is True as
        is. Any other thread (finished, absent, or no checkpointer) is left
        alone: False, and the caller must not drop the row's approval.
        """
        if self._app.checkpointer is None:
            return False
        await ensure_checkpoint_commit_allowed(project_id)
        config = self._run_config(project_id)
        snapshot = await self._app.aget_state(config)
        pending_next = (getattr(snapshot, "next", ()) or ()) if snapshot else ()
        pending = str(pending_next[0]) if pending_next else ""
        if pending == PHASE_FINAL_REVIEW:
            return True
        if pending != PHASE_APPROVED_HOLD:
            return False
        await self._app.ainvoke(
            Command(resume={_ACTION_KEY: REVIEW_ACTION_REOPEN}), config=config
        )
        return True

    async def get_state(self, project_id: str) -> CarouselWorkflowState | None:
        """Load persisted workflow state from checkpointer (WF-002).

        While parked at the internal approved_hold node the graph has a pending
        interrupt, but the carousel is approved and publishable: it must not surface as
        current_phase="approved_hold" or phase_status="awaiting_human". The stored
        final_review / approved values written by the final_review node are kept.
        """
        config = self._run_config(project_id)
        snapshot = await self._app.aget_state(config)
        if snapshot is None or snapshot.values is None:
            return None
        values = snapshot.values
        if not isinstance(values, dict):
            return None
        state = cast(CarouselWorkflowState, dict(values))
        pending_interrupts = getattr(snapshot, "interrupts", ()) or ()
        pending_tasks = getattr(snapshot, "tasks", ()) or ()
        has_task_interrupt = any(
            getattr(task, "interrupts", ()) for task in pending_tasks
        )
        pending_next = getattr(snapshot, "next", ()) or ()
        next_phase = (
            str(pending_next[0])
            if pending_next
            else str(getattr(pending_tasks[0], "name", ""))
            if pending_tasks
            else ""
        )
        held_at_approval = next_phase == PHASE_APPROVED_HOLD
        if next_phase and not held_at_approval:
            state["current_phase"] = next_phase
        if (pending_interrupts or has_task_interrupt) and not held_at_approval:
            state["phase_status"] = PHASE_STATUS_AWAITING_HUMAN
        self._merge_interrupt_review_payload(state, snapshot)
        return state


_INTERRUPT_FIRST_GATES: frozenset[str] = frozenset({
    PHASE_FINAL_REVIEW,
    PHASE_APPROVED_HOLD,
})
"""Gate nodes whose first statement is ``interrupt()``: a replay has no side effect."""


def _has_open_interrupt(snapshot: object) -> bool:
    """True when the snapshot holds an interrupt waiting for a human."""
    if getattr(snapshot, "interrupts", ()) or ():
        return True
    tasks = getattr(snapshot, "tasks", ()) or ()
    return any(getattr(task, "interrupts", ()) for task in tasks)


def is_parked_before_node(snapshot: object) -> bool:
    """True when a node is pending and no interrupt waits for a human.

    The approved-hold park is a held carousel, never a dead run.
    """
    if snapshot is None:
        return False
    pending_next = getattr(snapshot, "next", ()) or ()
    if not pending_next or str(pending_next[0]) == PHASE_APPROVED_HOLD:
        return False
    return not _has_open_interrupt(snapshot)


__all__ = ["CarouselWorkflowEngine", "is_parked_before_node"]
