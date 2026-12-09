"""Publish due site schedules: carousels without an autopilot run.

Nothing is sent to Graph while a carousel waits. When its time comes the carousel
row is locked, the schedule row deleted and committed, then the carousel is
published through the owner route's idempotent manual publish with its saved
caption. Deleting the row is the claim: a second tick finds nothing to take, so a
schedule fires once; the manual-publish ledger keeps the post itself to one. A
carousel no longer approved at its time expires and nothing is published.
"""

from __future__ import annotations

from dataclasses import dataclass

import structlog

from rag_backend.modules.autopilot.domain.exceptions import ManualPublishRefusedError
from rag_backend.modules.autopilot.domain.ports import (
    CarouselPublishSnapshot,
    CarouselPublishSource,
    Clock,
    PublishCheckpoint,
)
from rag_backend.modules.autopilot.domain.publish import ManualPublishCommand
from rag_backend.modules.autopilot.domain.schedule_ports import (
    CarouselRowLock,
    DueScheduleQuery,
)
from rag_backend.modules.autopilot.domain.site_schedule_ports import (
    ManualPublisher,
    SiteScheduleEntry,
    SiteScheduleStore,
)
from rag_backend.modules.autopilot.schedule_constants import (
    REASON_SCHEDULE_WITHDRAWN,
    SCHEDULE_SCAN_LIMIT,
)
from rag_backend.modules.autopilot.site_schedule_constants import (
    LOG_SITE_SCHEDULE_DUE,
    LOG_SITE_SCHEDULE_EXPIRED,
    LOG_SITE_SCHEDULE_PUBLISHED,
    LOG_SITE_SCHEDULE_REFUSED,
)
from rag_backend.modules.editorial.public import WORKFLOW_STATUS_APPROVED_FOR_PUBLISH

logger = structlog.get_logger()


@dataclass(frozen=True, kw_only=True)
class SiteScheduledPublishDeps:
    """Collaborators for one worker tick, on the tick's session."""

    store: SiteScheduleStore
    source: CarouselPublishSource
    lock: CarouselRowLock
    publisher: ManualPublisher
    checkpoint: PublishCheckpoint
    clock: Clock


class SiteScheduledPublishSweep:
    """Publish every due site schedule, or expire it when withdrawn."""

    def __init__(self, deps: SiteScheduledPublishDeps) -> None:
        self._deps = deps

    async def tick(self) -> int:
        """How many due carousels were handed to the publish."""
        query = DueScheduleQuery(now=self._deps.clock.now(), limit=SCHEDULE_SCAN_LIMIT)
        published = 0
        for entry in await self._deps.store.due(query):
            published += await self._fire(entry)
        await self._deps.checkpoint.commit()
        return published

    async def _fire(self, entry: SiteScheduleEntry) -> int:
        project_id = entry.project_id
        await self._deps.lock.lock(project_id)
        snapshot = await self._deps.source.load(project_id)
        taken = await self._deps.store.delete(project_id)
        await self._deps.checkpoint.commit()
        if not taken:
            return 0
        if snapshot is None or not _still_approved(snapshot):
            logger.info(
                LOG_SITE_SCHEDULE_EXPIRED,
                project_id=project_id,
                reason=REASON_SCHEDULE_WITHDRAWN,
            )
            return 0
        logger.info(LOG_SITE_SCHEDULE_DUE, project_id=project_id)
        return await self._publish(project_id, snapshot)

    async def _publish(self, project_id: str, snapshot: CarouselPublishSnapshot) -> int:
        command = ManualPublishCommand(
            project_id=project_id,
            caption=snapshot.caption,
            image_urls=snapshot.image_urls,
        )
        try:
            outcome = await self._deps.publisher.publish(command)
        except ManualPublishRefusedError as exc:
            logger.warning(
                LOG_SITE_SCHEDULE_REFUSED, project_id=project_id, code=exc.code
            )
            return 0
        logger.info(
            LOG_SITE_SCHEDULE_PUBLISHED,
            project_id=project_id,
            status=outcome.status,
            ig_post_id=outcome.ig_post_id,
        )
        return 1


def _still_approved(snapshot: CarouselPublishSnapshot) -> bool:
    """False when the carousel was sent back or rejected."""
    return snapshot.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH


__all__ = ["SiteScheduledPublishDeps", "SiteScheduledPublishSweep"]
