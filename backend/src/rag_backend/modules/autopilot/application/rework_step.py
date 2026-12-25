"""Apply an owner rework the webhook queued.

The webhook only records phase and feedback and answers Telegram at once.
The runner calls ``apply`` on the worker tick, where the LLM regeneration
has no ~100 s Cloudflare cap.

A "Fix issues" tap is queued the same way (phase marker
``AUTOFIX_REWORK_PHASE``). The tick runs the deterministic repair and
re-render, then hands the run to the normal final-review stop, which moves it
back to ``awaiting_owner`` and stages the fresh review (new lock version).

"Usar capa do Grok" also applies on an approved carousel (a cancelled
schedule), and so does a saved cover: the switch drops the approval with the
write, and the final-review stop then sends the review of the new render
(Pedro's decision, 2026-11-02).

A website cover switching slide 1 holds the run (phase marker
``COVER_REVIEW_HOLD_PHASE``): the tick waits until the switch releases it, or,
when the hold outlives its task (a restart), escalates the run, since slide 1
may then carry a cover no render shows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from rag_backend.modules.autopilot.application.publish_job import SystemClock
from rag_backend.modules.autopilot.application.run_recovery import RunRecovery
from rag_backend.modules.autopilot.constants import (
    GATE_FINAL_REVIEW,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING,
    REASON_PROJECT_MISSING,
    REASON_REVISION_CAP,
)
from rag_backend.modules.autopilot.cover_constants import (
    COVER_REVIEW_HOLD_PHASE,
    COVER_REWORK_PHASE,
    REASON_COVER_MISSING,
    REASON_COVER_RENDER_FAILED,
    REASON_COVER_REQUIRES_REVIEW,
    REASON_COVER_REVIEW_INTERRUPTED,
    REASON_REWORK_AFTER_APPROVAL,
)
from rag_backend.modules.autopilot.domain.autofix import (
    AutofixCommand,
    AutofixStatus,
    ContentAutofixer,
)
from rag_backend.modules.autopilot.domain.cover_hold import hold_active
from rag_backend.modules.autopilot.domain.cover_ports import (
    CoverOffers,
    CoverSwitchCommand,
    CoverSwitcher,
    CoverSwitchStatus,
)
from rag_backend.modules.autopilot.domain.gate import (
    EditorialDriver,
    GateSnapshot,
    ResumeCommand,
    ResumeStatus,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.ports import AutopilotRunRepository, Clock
from rag_backend.modules.autopilot.domain.recovery import RunRecoveryStore
from rag_backend.modules.autopilot.domain.saved_cover import SavedCoverShelf
from rag_backend.modules.autopilot.recovery_constants import REASON_REWORK_RETRY
from rag_backend.modules.autopilot.saved_cover_constants import (
    SAVED_COVER_REWORK_PHASE,
)
from rag_backend.modules.autopilot.webhook_constants import AUTOFIX_REWORK_PHASE
from rag_backend.modules.editorial.public import REVIEW_ACTION_REVISE


@dataclass(frozen=True, kw_only=True)
class ReworkDependencies:
    """Ports the rework step shares with the runner.

    ``covers`` / ``cover_switch`` are the owner's GrokBot cover choice and the
    slide-1 re-render, ``saved_covers`` the covers of earlier carousels; ``clock``
    ages a website cover hold.
    """

    runs: AutopilotRunRepository
    editorial: EditorialDriver
    recovery: RunRecoveryStore
    escalations: RunRecovery
    autofix: ContentAutofixer | None = None
    covers: CoverOffers | None = None
    saved_covers: SavedCoverShelf | None = None
    cover_switch: CoverSwitcher | None = None
    clock: Clock = field(default_factory=SystemClock)


class ReworkStep:
    """One queued rework: revise final review toward the owner's phase."""

    def __init__(self, deps: ReworkDependencies) -> None:
        self._deps = deps

    async def try_apply(self, run: AutopilotRun) -> int | None:
        """Revise once, or None when there is no rework to apply.

        A queued rework whose workflow already left final review was applied
        by an earlier tick that failed before it cleared the intent; it is
        dropped and the caller drives the run as usual.

        "Fix issues" and "Usar capa do Grok" are special reworks, not a revise.
        A fix or revise queued on a carousel approved meanwhile (on the website)
        cannot run there: the run is escalated, so the owner is told and the
        due tick never publishes the content they asked to change.
        """
        if run.rework_phase is None:
            return None
        project_id = run.carousel_project_id
        if project_id is None:
            await self._end(run, AutopilotRunState.ESCALATED, REASON_PROJECT_MISSING)
            return 1
        snapshot = await self._deps.editorial.read_gate(project_id)
        return await self._route(run, snapshot, project_id)

    async def _route(
        self, run: AutopilotRun, snapshot: GateSnapshot, project_id: str
    ) -> int | None:
        rework_phase = run.rework_phase or ""
        if _approved_meanwhile(snapshot, rework_phase):
            await self._escalate(run, project_id, REASON_REWORK_AFTER_APPROVAL)
            return 1
        if not _at_final_review(snapshot, rework_phase):
            await self._deps.recovery.clear_rework(run.run_id)
            return None
        special = {
            AUTOFIX_REWORK_PHASE: self._autofix,
            COVER_REWORK_PHASE: self._cover,
            SAVED_COVER_REWORK_PHASE: self._cover,
            COVER_REVIEW_HOLD_PHASE: self._held,
        }.get(rework_phase)
        if special is not None:
            return await special(run, snapshot, project_id)
        return await self._apply(run, snapshot, project_id)

    async def _autofix(
        self,
        run: AutopilotRun,
        snapshot: GateSnapshot,
        project_id: str,
    ) -> int | None:
        """Repair once; None hands the run to the final-review stop.

        A conflict keeps the intent for the next tick (fresh lock version).
        """
        autofix = self._deps.autofix
        if autofix is None:
            await self._end(run, AutopilotRunState.AWAITING_OWNER, REASON_REWORK_RETRY)
            return 1
        command = AutofixCommand(
            project_id=project_id, expected_version=snapshot.lock_version
        )
        outcome = await autofix.autofix(command)
        if outcome.status is AutofixStatus.CONFLICT:
            return 1
        await self._deps.recovery.clear_rework(run.run_id)
        return None

    async def _cover(
        self,
        run: AutopilotRun,
        snapshot: GateSnapshot,
        project_id: str,
    ) -> int | None:
        """Switch slide 1; None hands the run to the final-review stop.

        A conflict keeps the intent for the next tick; a cover whose file is
        gone sends the run back to the owner's review unchanged; a failed
        re-render is escalated (the owner is told), never reported as done.
        """
        status = await self._switch(run, snapshot, project_id)
        if status is None:
            await self._end(run, AutopilotRunState.AWAITING_OWNER, REASON_REWORK_RETRY)
            return 1
        if status is CoverSwitchStatus.CONFLICT:
            return 1
        back = _BACK_TO_OWNER.get(status)
        if back is not None:
            await self._end(run, AutopilotRunState.AWAITING_OWNER, back)
            return 1
        if status is CoverSwitchStatus.RENDER_FAILED:
            await self._escalate(run, project_id, REASON_COVER_RENDER_FAILED)
            return 1
        await self._deps.recovery.clear_rework(run.run_id)
        return None

    async def _switch(
        self, run: AutopilotRun, snapshot: GateSnapshot, project_id: str
    ) -> CoverSwitchStatus | None:
        """Put the owner's choice on slide 1; None when nothing here can.

        A saved cover is looked up again: one hidden since the tap, or of another
        company, is ``MISSING`` and slide 1 stays.
        """
        switcher, covers = self._deps.cover_switch, self._deps.covers
        if switcher is None or covers is None:
            return None
        cover = await covers.chosen_cover(run)
        if run.rework_phase == SAVED_COVER_REWORK_PHASE:
            chosen, shelf = run.rework_feedback, self._deps.saved_covers
            cover = (
                await shelf.slide_cover(project_id, UUID(chosen))
                if chosen and shelf is not None
                else None
            )
            if chosen and cover is None:
                return CoverSwitchStatus.MISSING
        return await switcher.switch(
            CoverSwitchCommand(
                project_id=project_id,
                expected_version=snapshot.lock_version,
                cover=cover,
            )
        )

    async def _held(
        self,
        run: AutopilotRun,
        snapshot: GateSnapshot,
        project_id: str,
    ) -> int | None:
        """Wait for the website cover switch; an outlived hold is escalated.

        The switch's task died (a restart): slide 1 may carry a cover no render
        shows, so the owner is told instead of being sent a review.
        """
        del snapshot
        if hold_active(run, self._deps.clock.now()):
            return 0
        await self._escalate(run, project_id, REASON_COVER_REVIEW_INTERRUPTED)
        return 1

    async def _apply(
        self,
        run: AutopilotRun,
        snapshot: GateSnapshot,
        project_id: str,
    ) -> int:
        result = await self._deps.editorial.resume(_revise(run, snapshot, project_id))
        if result.status is ResumeStatus.APPLIED:
            await self._deps.recovery.clear_rework(run.run_id)
            return 1
        if result.status is ResumeStatus.REVISION_CAP:
            await self._cap(run, project_id)
            return 1
        await self._end(run, AutopilotRunState.AWAITING_OWNER, REASON_REWORK_RETRY)
        return 1

    async def _cap(self, run: AutopilotRun, project_id: str) -> None:
        await self._escalate(run, project_id, REASON_REVISION_CAP)

    async def _escalate(self, run: AutopilotRun, project_id: str, reason: str) -> None:
        moved = await self._end(run, AutopilotRunState.ESCALATED, reason)
        if not moved:
            return
        after = await self._deps.editorial.read_gate(project_id)
        await self._deps.escalations.mark(run, after.lock_version)

    async def _end(
        self,
        run: AutopilotRun,
        new: AutopilotRunState,
        reason: str,
    ) -> bool:
        await self._deps.recovery.clear_rework(run.run_id)
        return await self._deps.runs.transition(
            TransitionCommand(
                run_id=run.run_id,
                expected=run.state,
                new=new,
                reason=reason,
            )
        )


_BACK_TO_OWNER: dict[CoverSwitchStatus, str] = {
    CoverSwitchStatus.MISSING: REASON_COVER_MISSING,
    CoverSwitchStatus.REQUIRES_REVIEW: REASON_COVER_REQUIRES_REVIEW,
}
"""Cover switch outcomes that leave slide 1 as it was and reopen the review."""


def _approved_meanwhile(snapshot: GateSnapshot, rework_phase: str) -> bool:
    """A fix or revise (not the GrokBot cover, not a website hold) at a final
    review that is already approved."""
    return (
        snapshot.phase == GATE_FINAL_REVIEW
        and snapshot.phase_status == PHASE_STATUS_APPROVED
        and rework_phase not in _APPROVED_REWORKS
    )


_OWNER_COVERS = frozenset({COVER_REWORK_PHASE, SAVED_COVER_REWORK_PHASE})
_APPROVED_REWORKS = _OWNER_COVERS | {COVER_REVIEW_HOLD_PHASE}


def _at_final_review(snapshot: GateSnapshot, rework_phase: str) -> bool:
    """Waiting in final review; the GrokBot cover also runs once approved there."""
    if snapshot.phase != GATE_FINAL_REVIEW:
        return False
    if snapshot.phase_status == PHASE_STATUS_AWAITING:
        return True
    return (
        rework_phase in _OWNER_COVERS and snapshot.phase_status == PHASE_STATUS_APPROVED
    )


def _revise(
    run: AutopilotRun,
    snapshot: GateSnapshot,
    project_id: str,
) -> ResumeCommand:
    return ResumeCommand(
        project_id=project_id,
        action=REVIEW_ACTION_REVISE,
        expected_version=snapshot.lock_version,
        feedback=run.rework_feedback or "",
        phase=GATE_FINAL_REVIEW,
        target_phase=run.rework_phase or "",
    )
