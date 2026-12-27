"""Decide the steps of the carousels that wait with the switch on.

A pass is safe to repeat and to interrupt: an approval is one transaction with the
queued step, the version check and the note of what was approved.
"""

from __future__ import annotations

import structlog

from rag_backend.modules.dashboard_autopilot.application.ports import (
    Desk,
    Desks,
    Verdict,
)
from rag_backend.modules.dashboard_autopilot.constants import (
    DRIVEN_PHASES,
    LOG_APPROVED,
    LOG_STEP_FAILED,
    LOG_STOPPED,
    Drive,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.domain.models import (
    CarouselStep,
    StepMark,
    Stop,
    Switch,
    ensure_approvable,
    is_due,
    person_needed,
)

logger = structlog.get_logger()


class AutopilotDrive:
    """One pass over the waiting carousels."""

    def __init__(self, desks: Desks, drive: Drive = Drive.AUTOPILOT) -> None:
        self._desks = desks
        self._phases = DRIVEN_PHASES[drive]

    async def run_once(self) -> int:
        """Decide every waiting step once; how many were approved."""
        approved = 0
        async for project_id in self._desks.waiting():
            try:
                approved += await self._one(project_id)
            except Exception:
                logger.exception(LOG_STEP_FAILED, project_id=project_id)
        return approved

    async def _one(self, project_id: str) -> int:
        async with self._desks.open(project_id) as desk:
            if desk is None:
                return 0
            switch = await desk.switches.hold(project_id)
            step = await desk.carousels.step(project_id)
            if step is None or not self._is_due(switch, step):
                return 0
            if not await _is_free(desk, project_id):
                return 0
            needed = person_needed(switch, step)
            if needed is not None:
                await _stop(desk, project_id, Stop(reason=needed, at=step.mark))
                return 0
            return await _act(desk, project_id, step.mark)

    def _is_due(self, switch: Switch, step: CarouselStep) -> bool:
        """One of the steps of this drive waits for it."""
        return step.mark.phase in self._phases and is_due(switch, step)


async def _is_free(desk: Desk, project_id: str) -> bool:
    """Not the owner's autopilot's, and nothing runs or waits in line for it."""
    if await desk.carousels.is_owners(project_id):
        return False
    return not await desk.carousels.is_busy(project_id)


async def _act(desk: Desk, project_id: str, mark: StepMark) -> int:
    """Follow the checks. A reading of another step than ``mark`` decides nothing."""
    checked = await desk.check(project_id)
    if checked.verdict is Verdict.WAITING or checked.mark != mark:
        return 0
    if checked.verdict is Verdict.HELD:
        stop = Stop(reason=checked.reason, at=mark, detail=checked.detail)
        await _stop(desk, project_id, stop)
        return 0
    ensure_approvable(mark.phase)
    if await desk.has_unapplied_edit(project_id):
        await _stop(desk, project_id, Stop(reason=StopReason.UNAPPLIED_EDIT, at=mark))
        return 0
    version = await desk.approve(project_id, mark)
    if version is None:
        return 0
    await desk.switches.approved(project_id, StepMark(mark.phase, version))
    await desk.commit()
    logger.info(LOG_APPROVED, project_id=project_id, phase=mark.phase)
    await desk.announce(project_id, mark.phase)
    return 1


async def _stop(desk: Desk, project_id: str, stop: Stop) -> None:
    if (await desk.switches.read(project_id)).stop == stop:
        return
    await desk.switches.stopped(project_id, stop)
    await desk.commit()
    logger.info(
        LOG_STOPPED,
        project_id=project_id,
        phase=stop.at.phase,
        reason=stop.reason.value,
    )


__all__ = ["AutopilotDrive"]
