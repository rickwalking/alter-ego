"""Public facade for the autopilot bounded context.

Cross-module code imports only the symbols re-exported here (and from the
package ``__init__``). Import Linter rejects imports of the private
subpackages.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, cast

from rag_backend.modules.autopilot.api.views import (
    AutopilotRunView,
    InstagramStatusView,
)
from rag_backend.modules.autopilot.application.service import AutopilotService
from rag_backend.modules.autopilot.bootstrap import (
    AutopilotBootstrapDeps,
    AutopilotRunnerTickAdapter,
    AutopilotTickConfig,
    InstagramPublishTickAdapter,
    InstagramTickConfig,
    ManualInstagramPublishRequest,
    bootstrap_module,
    build_autopilot_runner_tick,
    build_instagram_publish_tick,
    manual_instagram_publish,
    notifier_is_configured,
)
from rag_backend.modules.autopilot.bootstrap_credentials import (
    CredentialRefreshTickAdapter,
    CredentialTickConfig,
    build_credential_refresh_tick,
    build_stored_instagram_token_provider,
    credential_tick_config,
    encryption_key_usable,
    prepare_instagram_credentials,
)
from rag_backend.modules.autopilot.bootstrap_telegram import (
    TelegramNotifyTickAdapter,
    TelegramTickConfig,
    build_telegram_notify_tick,
)
from rag_backend.modules.autopilot.domain.exceptions import (
    InvalidAutopilotTransition,
    ManualPublishRefusedError,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.publish import ManualPublishOutcome
from rag_backend.modules.autopilot.domain.site_schedule_ports import SiteScheduleResult
from rag_backend.modules.autopilot.domain.site_slots import SiteSlot, SiteSlotDay
from rag_backend.modules.autopilot.site_schedule_constants import (
    STATUS_APPROVE_REFUSED,
    STATUS_NOT_ALLOWED,
    STATUS_NOT_SCHEDULED,
    STATUS_TIME_PAST,
    STATUS_TIME_TOO_FAR,
)
from rag_backend.modules.autopilot.step_check import (
    StepCheck,
    StepCheckConfig,
    StepVerdict,
    check_step,
)

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from rag_backend.domain.models.carousel_creator_asset import (
        CreatorAssetTopicUsage,
    )
    from rag_backend.modules.autopilot.bootstrap_site_publish import EditorialBuild
    from rag_backend.modules.autopilot.infrastructure.cover_offers import (
        ProjectCoverOffer,
    )
    from rag_backend.modules.autopilot.infrastructure.cover_review_hold import (
        SessionCoverReviewHold,
    )

__all__ = [
    "STATUS_APPROVE_REFUSED",
    "STATUS_NOT_ALLOWED",
    "STATUS_NOT_SCHEDULED",
    "STATUS_TIME_PAST",
    "STATUS_TIME_TOO_FAR",
    "AutopilotBootstrapDeps",
    "AutopilotRunState",
    "AutopilotRunView",
    "AutopilotRunnerTickAdapter",
    "AutopilotService",
    "AutopilotTickConfig",
    "CredentialRefreshTickAdapter",
    "CredentialTickConfig",
    "InstagramPublishTickAdapter",
    "InstagramStatusView",
    "InstagramTickConfig",
    "InvalidAutopilotTransition",
    "ManualInstagramPublishRequest",
    "ManualPublishOutcome",
    "ManualPublishRefusedError",
    "SiteScheduleRequest",
    "SiteScheduleResult",
    "SiteSlot",
    "SiteSlotDay",
    "StepCheck",
    "StepCheckConfig",
    "StepVerdict",
    "TelegramNotifyTickAdapter",
    "TelegramTickConfig",
    "TransitionCommand",
    "approve_for_site_publish",
    "bootstrap_module",
    "build_autopilot_runner_tick",
    "build_credential_refresh_tick",
    "build_instagram_publish_tick",
    "build_stored_instagram_token_provider",
    "build_telegram_notify_tick",
    "check_step",
    "cover_review_hold",
    "cover_topics_using",
    "credential_tick_config",
    "driven_by_owner_autopilot",
    "drop_site_schedule",
    "encryption_key_usable",
    "manual_instagram_publish",
    "notifier_is_configured",
    "prepare_instagram_credentials",
    "project_cover_offer",
    "ready_approved_run",
    "register_persistence_models",
    "schedule_site_publish",
    "site_publish_schedulable",
    "site_publish_scheduled_at",
    "site_publish_slots",
    "unschedule_site_publish",
]


async def approve_for_site_publish(
    session: AsyncSession, app_state: object, project_id: str
) -> bool:
    """Approve a final-review carousel for an Instagram publish from the site.

    Runs the Telegram "Publicar agora" steps on the request session (``app_state``
    holds the editorial engine factory). False when the approve was refused or the
    engine is not wired; the caller publishes only after True.
    """
    from rag_backend.modules.autopilot.bootstrap_site_publish import (
        build_site_publish_approval,
    )

    build = _editorial_build(session, app_state)
    if build is None:
        return False
    return await build_site_publish_approval(build).approve_for_publish(project_id)


async def ready_approved_run(session: AsyncSession, project_id: str) -> None:
    """Let the autopilot run of an approved carousel be published from the site."""
    from rag_backend.modules.autopilot.bootstrap_site_publish import (
        build_approved_publish,
    )

    await build_approved_publish(session).ready_run(project_id)


@dataclass(frozen=True, kw_only=True)
class SiteScheduleRequest:
    """One publish-page schedule action: the request session, the app state that
    holds the editorial engine factory, the carousel and (to schedule) the time."""

    session: AsyncSession
    app_state: object
    project_id: str
    at: datetime | None = None


async def schedule_site_publish(request: SiteScheduleRequest) -> SiteScheduleResult:
    """Schedule or move the carousel's Instagram publish to ``request.at``."""
    from rag_backend.modules.autopilot.application.site_schedule import (
        SiteScheduleCommand,
    )
    from rag_backend.modules.autopilot.bootstrap_site_schedule import (
        build_site_schedule,
    )

    build = _editorial_build(request.session, request.app_state)
    if build is None or request.at is None:
        return SiteScheduleResult(status=STATUS_APPROVE_REFUSED)
    command = SiteScheduleCommand(project_id=request.project_id, at=request.at)
    return await build_site_schedule(build).schedule(command)


async def unschedule_site_publish(request: SiteScheduleRequest) -> SiteScheduleResult:
    """Cancel the carousel's scheduled Instagram publish."""
    from rag_backend.modules.autopilot.bootstrap_site_schedule import (
        build_site_schedule,
    )

    build = _editorial_build(request.session, request.app_state)
    if build is None:
        return SiteScheduleResult(status=STATUS_NOT_SCHEDULED)
    return await build_site_schedule(build).unschedule(request.project_id)


async def site_publish_scheduled_at(
    session: AsyncSession, project_id: str
) -> datetime | None:
    """When the carousel is scheduled (from Telegram or the site), or None."""
    from rag_backend.modules.autopilot.application.site_schedule_reads import (
        scheduled_time,
    )
    from rag_backend.modules.autopilot.bootstrap_site_schedule import (
        schedule_read_deps,
    )

    return await scheduled_time(schedule_read_deps(session), project_id)


async def site_publish_schedulable(session: AsyncSession, project_id: str) -> bool:
    """The carousel is approved for publish or waits at its final review."""
    from rag_backend.infrastructure.config.settings import get_settings
    from rag_backend.modules.autopilot.application.site_schedule_reads import (
        schedulable,
    )
    from rag_backend.modules.autopilot.bootstrap_site_schedule import (
        stage_read_deps,
    )

    base_url = get_settings().carousel_public_base_url
    return await schedulable(stage_read_deps(session, base_url), project_id)


async def drop_site_schedule(session: AsyncSession, project_id: str) -> None:
    """Forget a run-less carousel's site schedule ("Publicar agora" publishes now)."""
    from rag_backend.modules.autopilot.infrastructure.site_schedule_store import (
        SqlSiteScheduleStore,
    )

    await SqlSiteScheduleStore(session).delete(project_id)


async def site_publish_slots(
    session: AsyncSession, project_id: str
) -> tuple[SiteSlotDay, ...]:
    """The schedule picker's seven days with their recommended times."""
    from rag_backend.infrastructure.config.settings import get_settings
    from rag_backend.modules.autopilot.application.site_schedule_reads import (
        slot_days,
    )
    from rag_backend.modules.autopilot.bootstrap_site_schedule import slot_read_deps

    return await slot_days(slot_read_deps(session, get_settings()), project_id)


def _editorial_build(session: AsyncSession, app_state: object) -> EditorialBuild | None:
    """The editorial build of one request, or None when no engine is wired."""
    from rag_backend.infrastructure.config.settings import get_settings
    from rag_backend.modules.autopilot.bootstrap_site_publish import EditorialBuild
    from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
        EngineFactory,
    )
    from rag_backend.modules.autopilot.webhook_constants import APP_STATE_ENGINE

    factory = getattr(app_state, APP_STATE_ENGINE, None)
    if not callable(factory):
        return None
    return EditorialBuild(
        session=session,
        settings=get_settings(),
        engine_factory=cast(EngineFactory, factory),
    )


def project_cover_offer(session: AsyncSession) -> ProjectCoverOffer:
    """The GrokBot cover offered to a carousel's run (``offer(id)``)."""
    from rag_backend.modules.autopilot.infrastructure.cover_offers import (
        ProjectCoverOffer,
    )

    return ProjectCoverOffer(session)


def cover_review_hold() -> SessionCoverReviewHold:
    """The hold of a run's Telegram review while a website cover changes slide 1."""
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.modules.autopilot.infrastructure.cover_review_hold import (
        SessionCoverReviewHold,
    )

    return SessionCoverReviewHold(get_session_maker())


async def cover_topics_using(
    session: AsyncSession, creator_asset_id: UUID
) -> tuple[CreatorAssetTopicUsage, ...]:
    """The GrokBot cover rows (and their topics) that use a creator asset."""
    from rag_backend.modules.autopilot.infrastructure.cover_store import (
        SqlCoverAssetStore,
    )

    return await SqlCoverAssetStore(session).topics_using(creator_asset_id)


async def driven_by_owner_autopilot(session: AsyncSession, project_id: str) -> bool:
    """Whether a run of the owner's autopilot made or drives the carousel."""
    from sqlalchemy import select

    from rag_backend.modules.autopilot.infrastructure.models import AutopilotRunModel

    run = await session.scalar(
        select(AutopilotRunModel.id)
        .where(AutopilotRunModel.carousel_project_id == project_id)
        .limit(1)
    )
    return run is not None


def register_persistence_models() -> tuple[str, ...]:
    """Import ORM models so their tables attach to ``Base.metadata``.

    Returns the registered table names. Callers (the shared model package)
    use the call for its side effect; the tuple keeps the import live.
    """
    from rag_backend.modules.autopilot.infrastructure.boost_models import (
        BoostRequestModel,
    )
    from rag_backend.modules.autopilot.infrastructure.cover_models import (
        AutopilotCoverAssetModel,
    )
    from rag_backend.modules.autopilot.infrastructure.found_cover_models import (
        AutopilotFoundCoverModel,
    )
    from rag_backend.modules.autopilot.infrastructure.insights_models import (
        IgMediaModel,
        InstagramAudienceHoursModel,
        InstagramPostInsightsModel,
    )
    from rag_backend.modules.autopilot.infrastructure.models import (
        AutopilotRunModel,
        InstagramStoryModel,
        IntegrationCredentialModel,
        ManualPublishModel,
        NotifyCursorModel,
        ServedSignalUrlModel,
        TelegramUpdateModel,
        TopicCandidateModel,
        XBrowserSignalModel,
    )
    from rag_backend.modules.autopilot.infrastructure.repost_models import (
        ReelFactsModel,
        RepostModel,
    )
    from rag_backend.modules.autopilot.infrastructure.repost_source_models import (
        RepostSourceModel,
    )
    from rag_backend.modules.autopilot.infrastructure.site_schedule_models import (
        SitePublishScheduleModel,
    )

    return (
        AutopilotRunModel.__tablename__,
        TopicCandidateModel.__tablename__,
        IntegrationCredentialModel.__tablename__,
        TelegramUpdateModel.__tablename__,
        ServedSignalUrlModel.__tablename__,
        XBrowserSignalModel.__tablename__,
        ManualPublishModel.__tablename__,
        NotifyCursorModel.__tablename__,
        InstagramStoryModel.__tablename__,
        InstagramPostInsightsModel.__tablename__,
        InstagramAudienceHoursModel.__tablename__,
        IgMediaModel.__tablename__,
        BoostRequestModel.__tablename__,
        AutopilotCoverAssetModel.__tablename__,
        AutopilotFoundCoverModel.__tablename__,
        RepostModel.__tablename__,
        ReelFactsModel.__tablename__,
        RepostSourceModel.__tablename__,
        SitePublishScheduleModel.__tablename__,
    )
