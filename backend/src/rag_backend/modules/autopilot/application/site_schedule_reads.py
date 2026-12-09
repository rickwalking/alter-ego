"""What the publish page reads about a schedule: whether the carousel may be
scheduled, its time, and the picker's slots."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from rag_backend.modules.autopilot.application.reopen_recovery import (
    ReopenedReviewSource,
)
from rag_backend.modules.autopilot.domain.models import AutopilotRunState
from rag_backend.modules.autopilot.domain.ports import (
    AutopilotRunRepository,
    CarouselPublishSource,
    Clock,
)
from rag_backend.modules.autopilot.domain.pov_schedule import is_pov_run
from rag_backend.modules.autopilot.domain.recommend import RecommendQuery
from rag_backend.modules.autopilot.domain.schedule_ports import ScheduleSignalsSource
from rag_backend.modules.autopilot.domain.site_schedule_ports import SiteScheduleStore
from rag_backend.modules.autopilot.domain.site_slots import SiteSlotDay, site_slot_days
from rag_backend.modules.editorial.public import WORKFLOW_STATUS_APPROVED_FOR_PUBLISH


@dataclass(frozen=True, kw_only=True)
class ScheduleReadDeps:
    """The runs and the site schedule rows."""

    runs: AutopilotRunRepository
    store: SiteScheduleStore


@dataclass(frozen=True, kw_only=True)
class StageReadDeps:
    """The carousel's publish facts and its final-review state."""

    carousels: CarouselPublishSource
    reviews: ReopenedReviewSource


@dataclass(frozen=True, kw_only=True)
class SlotReadDeps:
    """The runs, the recommender's signals and the clock."""

    runs: AutopilotRunRepository
    signals: ScheduleSignalsSource
    clock: Clock


async def scheduled_time(deps: ScheduleReadDeps, project_id: str) -> datetime | None:
    """When the carousel is scheduled: its run's time, or its site row's."""
    run = await deps.runs.find_by_carousel(project_id)
    if run is None:
        return await deps.store.get(project_id)
    if run.state is not AutopilotRunState.SCHEDULED:
        return None
    return run.scheduled_at


async def schedulable(deps: StageReadDeps, project_id: str) -> bool:
    """Approved for publish, or waiting at final review (as "Publicar agora")."""
    snapshot = await deps.carousels.load(project_id)
    if snapshot is None:
        return False
    if snapshot.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH:
        return True
    return await deps.reviews.reopened(project_id)


async def slot_days(deps: SlotReadDeps, project_id: str) -> tuple[SiteSlotDay, ...]:
    """The picker's days and times; a POV run gets the POV plan's slots."""
    run = await deps.runs.find_by_carousel(project_id)
    query = RecommendQuery(
        now=deps.clock.now(),
        pov=run is not None and is_pov_run(run),
        signals=await deps.signals.load(),
    )
    return site_slot_days(query)


__all__ = [
    "ScheduleReadDeps",
    "SlotReadDeps",
    "StageReadDeps",
    "schedulable",
    "scheduled_time",
    "slot_days",
]
