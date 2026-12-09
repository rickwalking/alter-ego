"""Wire the publish page's schedule actions and reads on the request session."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.autopilot.application.owner_approval import (
    FinalReviewApproval,
)
from rag_backend.modules.autopilot.application.publish_job import SystemClock
from rag_backend.modules.autopilot.application.site_schedule import (
    SiteSchedule,
    SiteScheduleDeps,
)
from rag_backend.modules.autopilot.application.site_schedule_reads import (
    ScheduleReadDeps,
    SlotReadDeps,
    StageReadDeps,
)
from rag_backend.modules.autopilot.bootstrap_site_publish import (
    EditorialBuild,
    editorial_driver,
)
from rag_backend.modules.autopilot.infrastructure.audience_gateway import (
    build_audience_gateway,
)
from rag_backend.modules.autopilot.infrastructure.carousel_release import (
    PublishingCarouselReleaser,
)
from rag_backend.modules.autopilot.infrastructure.carousel_source import (
    PublishingCarouselSource,
)
from rag_backend.modules.autopilot.infrastructure.repository import (
    SqlAlchemyAutopilotRepository,
)
from rag_backend.modules.autopilot.infrastructure.schedule_signals import (
    ScheduleSignalsConfig,
    SqlScheduleSignals,
)
from rag_backend.modules.autopilot.infrastructure.schedule_store import (
    EditorialReopenedReviews,
)
from rag_backend.modules.autopilot.infrastructure.site_schedule_store import (
    SqlSiteScheduleStore,
)


def build_site_schedule(build: EditorialBuild) -> SiteSchedule:
    """The schedule, move and cancel actions, on the request session."""
    approval = FinalReviewApproval(
        editorial=editorial_driver(build),
        release_port=PublishingCarouselReleaser(build.session),
        carousels=PublishingCarouselSource(
            build.session, build.settings.carousel_public_base_url
        ),
    )
    return SiteSchedule(
        SiteScheduleDeps(
            runs=SqlAlchemyAutopilotRepository(build.session),
            approval=approval,
            store=SqlSiteScheduleStore(build.session),
            clock=SystemClock(),
        )
    )


def schedule_read_deps(session: AsyncSession) -> ScheduleReadDeps:
    """The runs and site rows the scheduled-time read needs."""
    return ScheduleReadDeps(
        runs=SqlAlchemyAutopilotRepository(session),
        store=SqlSiteScheduleStore(session),
    )


def stage_read_deps(session: AsyncSession, public_base_url: str) -> StageReadDeps:
    """The carousel source and the final-review read of the stage check."""
    return StageReadDeps(
        carousels=PublishingCarouselSource(session, public_base_url),
        reviews=EditorialReopenedReviews(session),
    )


def slot_read_deps(session: AsyncSession, settings: Settings) -> SlotReadDeps:
    """The runs, the recommender's signals (Graph audience, cached) and the clock."""
    clock = SystemClock()
    return SlotReadDeps(
        runs=SqlAlchemyAutopilotRepository(session),
        signals=SqlScheduleSignals(
            ScheduleSignalsConfig(
                session=session,
                clock=clock,
                audience=build_audience_gateway(settings),
                ig_user_id=settings.meta_ig_user_id,
            )
        ),
        clock=clock,
    )


__all__ = [
    "build_site_schedule",
    "schedule_read_deps",
    "slot_read_deps",
    "stage_read_deps",
]
