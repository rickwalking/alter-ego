"""What the autopilot sees of the carousels."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.carousel_workflow import PHASE_STATUS_AWAITING_HUMAN
from rag_backend.modules.autopilot.public import driven_by_owner_autopilot
from rag_backend.modules.dashboard_autopilot.constants import (
    DRIVEN_PHASES,
    Drive,
    StopReason,
)
from rag_backend.modules.dashboard_autopilot.domain.models import (
    CarouselStep,
    StepMark,
)
from rag_backend.modules.dashboard_autopilot.infrastructure.switch_rows import (
    switch_table,
)
from rag_backend.modules.editorial.public import is_carousel_project_lock_held_session
from rag_backend.modules.generation_queue.public import projects_with_active_runs

_FIRST_VERSION = 1


@dataclass(frozen=True)
class SqlCarousels:
    """Reads on the caller's session; changes nothing."""

    session: AsyncSession

    async def step(self, project_id: str) -> CarouselStep | None:
        """Where the carousel is now, or None when it is gone."""
        from rag_backend.infrastructure.database.models import CarouselProjectModel

        found = (
            await self.session.execute(
                select(
                    CarouselProjectModel.current_phase,
                    CarouselProjectModel.phase_status,
                    CarouselProjectModel.lock_version,
                    CarouselProjectModel.assigned_reviewer_id,
                    CarouselProjectModel.archived_at,
                ).where(CarouselProjectModel.id == project_id)
            )
        ).one_or_none()
        if found is None:
            return None
        phase, status, version, reviewer, archived_at = found
        return CarouselStep(
            mark=StepMark(phase or "", int(version or _FIRST_VERSION)),
            status=status or "",
            assigned_reviewer=reviewer,
            is_archived=archived_at is not None,
        )

    async def is_owners(self, project_id: str) -> bool:
        """The owner's own autopilot made or drives it."""
        return await driven_by_owner_autopilot(self.session, project_id)

    async def is_busy(self, project_id: str) -> bool:
        """A queued step or a change of its slides is under way."""
        if await projects_with_active_runs(self.session, [project_id]):
            return True
        return await is_carousel_project_lock_held_session(self.session, project_id)


async def waiting_carousels(
    session: AsyncSession, drive: Drive = Drive.AUTOPILOT
) -> list[str]:
    """Switched on, waiting at a step of ``drive``, and not stopped at that step.

    A stop for an edit in the editor is looked at again until the edit is gone.
    """
    from rag_backend.infrastructure.database.models import CarouselProjectModel

    switch, carousel = switch_table(drive), CarouselProjectModel
    found = await session.scalars(
        select(switch.project_id)
        .join(carousel, carousel.id == switch.project_id)
        .where(
            switch.is_on.is_(True),
            carousel.archived_at.is_(None),
            carousel.phase_status == PHASE_STATUS_AWAITING_HUMAN,
            carousel.current_phase.in_(DRIVEN_PHASES[drive]),
            or_(
                switch.stop_version.is_(None),
                switch.stop_reason == StopReason.UNAPPLIED_EDIT.value,
                switch.stop_version != carousel.lock_version,
                switch.stop_phase != carousel.current_phase,
            ),
        )
        .order_by(switch.set_at)
    )
    return list(found)


__all__ = ["SqlCarousels", "waiting_carousels"]
