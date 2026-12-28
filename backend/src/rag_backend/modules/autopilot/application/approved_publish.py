"""Hand an approved carousel's autopilot run to the publish of the site.

Approving in the studio leaves the run where it was: waiting for the owner, on its
time, or ended by the review window. "Publicar agora" then has nothing left to
approve, but the run still has to move before its own publish path posts it. Every
move is a compare-and-set, and that path refuses whatever is still elsewhere, so a
tap on Telegram, the worker and a second press never post the carousel twice.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from rag_backend.modules.autopilot.application.owner_steps import (
    APPROVE_FAILED_STEP,
    APPROVE_STEP,
    EXPIRED_PUBLISH_STEP,
    RETRY_STEP,
    OwnerStep,
)
from rag_backend.modules.autopilot.application.schedule_steps import (
    SCHEDULED_PUBLISH_NOW_STEP,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.owner_ports import (
    CarouselReleaser,
    ReleaseCommand,
)
from rag_backend.modules.autopilot.domain.ports import AutopilotRunRepository

_STEPS: Mapping[AutopilotRunState, OwnerStep] = MappingProxyType({
    step.expected: step
    for step in (
        APPROVE_STEP,
        SCHEDULED_PUBLISH_NOW_STEP,
        RETRY_STEP,
        EXPIRED_PUBLISH_STEP,
    )
})


@dataclass(frozen=True, kw_only=True)
class ApprovedPublish:
    """The runs and the public release of one request."""

    runs: AutopilotRunRepository
    release_port: CarouselReleaser

    async def ready_run(self, project_id: str) -> None:
        """Move the run of an approved carousel to ``publishing`` and release it.

        A carousel without a run, a posted run and a run that is being worked on stay
        as they are. A carousel that cannot be released fails its run.
        """
        run = await self.runs.find_by_carousel(project_id)
        if run is None or run.ig_post_id:
            return
        step = _STEPS.get(run.state)
        if step is None or not await self._apply(run, step):
            return
        if not await self.release_port.release(ReleaseCommand(project_id=project_id)):
            await self._apply(run, APPROVE_FAILED_STEP)

    async def _apply(self, run: AutopilotRun, step: OwnerStep) -> bool:
        return await self.runs.transition(
            TransitionCommand(
                run_id=run.run_id,
                expected=step.expected,
                new=step.new,
                reason=step.reason,
            )
        )


__all__ = ["ApprovedPublish"]
