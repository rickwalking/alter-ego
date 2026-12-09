"""Wire the scheduled-publish due sweep for one worker tick.

Kept beside ``bootstrap.py`` so that file stays under 400 lines.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.autopilot.application.publish_job import SystemClock
from rag_backend.modules.autopilot.application.reopen_recovery import (
    ReopenRecovery,
    ReopenRecoveryDeps,
)
from rag_backend.modules.autopilot.application.scheduled_publish import (
    ScheduledPublishDependencies,
    ScheduledPublishSweep,
)
from rag_backend.modules.autopilot.application.site_scheduled_publish import (
    SiteScheduledPublishDeps,
    SiteScheduledPublishSweep,
)
from rag_backend.modules.autopilot.domain.site_schedule_ports import ManualPublisher
from rag_backend.modules.autopilot.infrastructure.carousel_release import (
    PublishingCarouselReleaser,
)
from rag_backend.modules.autopilot.infrastructure.carousel_source import (
    PublishingCarouselSource,
)
from rag_backend.modules.autopilot.infrastructure.publish_notifier import (
    OutboxPublishNotifier,
)
from rag_backend.modules.autopilot.infrastructure.repository import (
    SqlAlchemyAutopilotRepository,
)
from rag_backend.modules.autopilot.infrastructure.schedule_store import (
    EditorialCarouselRowLock,
    EditorialReopenedReviews,
    SqlScheduledRuns,
)
from rag_backend.modules.autopilot.infrastructure.site_schedule_store import (
    SqlSiteScheduleStore,
)


def scheduled_publish_sweep(
    session: AsyncSession, public_base_url: str
) -> ScheduledPublishSweep:
    """The due sweep on the tick's session."""
    repo = SqlAlchemyAutopilotRepository(session)
    scheduled = SqlScheduledRuns(session)
    recovery = ReopenRecovery(
        ReopenRecoveryDeps(
            runs=repo,
            scheduled=scheduled,
            reviews=EditorialReopenedReviews(session),
            checkpoint=repo,
            clock=SystemClock(),
        )
    )
    return ScheduledPublishSweep(
        ScheduledPublishDependencies(
            runs=repo,
            scheduled=scheduled,
            source=PublishingCarouselSource(session, public_base_url),
            release=PublishingCarouselReleaser(session),
            notifier=OutboxPublishNotifier(session),
            checkpoint=repo,
            clock=SystemClock(),
            lock=EditorialCarouselRowLock(session),
            recovery=recovery,
        )
    )


def site_scheduled_publish_sweep(
    session: AsyncSession, publisher: ManualPublisher, public_base_url: str
) -> SiteScheduledPublishSweep:
    """The due sweep of site schedules (carousels without a run)."""
    return SiteScheduledPublishSweep(
        SiteScheduledPublishDeps(
            store=SqlSiteScheduleStore(session),
            source=PublishingCarouselSource(session, public_base_url),
            lock=EditorialCarouselRowLock(session),
            publisher=publisher,
            checkpoint=SqlAlchemyAutopilotRepository(session),
            clock=SystemClock(),
        )
    )
