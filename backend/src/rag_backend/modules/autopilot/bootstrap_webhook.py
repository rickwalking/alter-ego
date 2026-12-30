"""Wire the owner-action use case for one request session."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.autopilot.api.boost import limits_from
from rag_backend.modules.autopilot.application.owner_actions import (
    OwnerActionDeps,
    OwnerActionService,
)
from rag_backend.modules.autopilot.application.publish_job import SystemClock
from rag_backend.modules.autopilot.bootstrap_found_cover import found_covers
from rag_backend.modules.autopilot.bootstrap_repost import SnapshotMetrics
from rag_backend.modules.autopilot.bootstrap_site_publish import (
    EditorialBuild,
    editorial_driver,
)
from rag_backend.modules.autopilot.infrastructure.audience_gateway import (
    build_audience_gateway,
)
from rag_backend.modules.autopilot.infrastructure.backlog_store import SqlBacklogStore
from rag_backend.modules.autopilot.infrastructure.boost_store import SqlBoostStore
from rag_backend.modules.autopilot.infrastructure.carousel_release import (
    PublishingCarouselReleaser,
)
from rag_backend.modules.autopilot.infrastructure.carousel_retrier import (
    QueueCarouselRetrier,
)
from rag_backend.modules.autopilot.infrastructure.carousel_source import (
    PublishingCarouselSource,
)
from rag_backend.modules.autopilot.infrastructure.content_autofixer import (
    AutofixerConfig,
    InProcessContentAutofixer,
)
from rag_backend.modules.autopilot.infrastructure.cover_offers import (
    SqlCoverChoices,
)
from rag_backend.modules.autopilot.infrastructure.dead_letter_runs import (
    SqlDeadLetterRuns,
)
from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
    EngineFactory,
)
from rag_backend.modules.autopilot.infrastructure.meta_ads_gateway import (
    SettingsCampaignPauser,
)
from rag_backend.modules.autopilot.infrastructure.notice_source import SqlNoticeLogStore
from rag_backend.modules.autopilot.infrastructure.pending_rework import (
    SqlPendingReworkStore,
)
from rag_backend.modules.autopilot.infrastructure.queue_control import SqlQueueControl
from rag_backend.modules.autopilot.infrastructure.repository import (
    SqlAlchemyAutopilotRepository,
)
from rag_backend.modules.autopilot.infrastructure.repost_store import SqlRepostStore
from rag_backend.modules.autopilot.infrastructure.run_recovery_store import (
    SqlRunRecoveryStore,
)
from rag_backend.modules.autopilot.infrastructure.saved_covers import (
    EditorialSavedCovers,
)
from rag_backend.modules.autopilot.infrastructure.schedule_signals import (
    ScheduleSignalsConfig,
    SqlScheduleSignals,
)
from rag_backend.modules.autopilot.infrastructure.telegram_reply import (
    ReplyClientConfig,
    TelegramOwnerMessenger,
)


@dataclass(frozen=True, kw_only=True)
class OwnerActionBuild:
    """Session, settings, and the editorial engine factory for one request."""

    session: AsyncSession
    settings: Settings
    engine_factory: EngineFactory


def build_owner_action_service(build: OwnerActionBuild) -> OwnerActionService:
    """Compose the webhook use case from the request session.

    The cover service backs “Usar capa do Grok” on the thesis and review messages,
    and the saved covers “Trocar a capa” on the review.
    """
    repo = SqlAlchemyAutopilotRepository(build.session)
    driver = editorial_driver(
        EditorialBuild(
            session=build.session,
            settings=build.settings,
            engine_factory=build.engine_factory,
        )
    )
    token = build.settings.telegram_bot_token.get_secret_value()
    covers = found_covers(build.session)
    deps = OwnerActionDeps(
        runs=repo,
        updates=repo,
        pending=SqlPendingReworkStore(repo, SqlNoticeLogStore(build.session)),
        editorial=driver,
        release=PublishingCarouselReleaser(build.session),
        messenger=TelegramOwnerMessenger(ReplyClientConfig(token=token)),
        recovery=SqlRunRecoveryStore(build.session),
        clock=SystemClock(),
        owner_chat_id=build.settings.telegram_owner_chat_id,
        owner_user_id=build.settings.autopilot_owner_user_id,
        carousels=PublishingCarouselSource(
            build.session, build.settings.carousel_public_base_url
        ),
        default_publish=build.settings.autopilot_default_publish,
        autofix=InProcessContentAutofixer(
            AutofixerConfig(session=build.session, engine_factory=build.engine_factory)
        ),
        topics=repo,
        schedule_signals=_schedule_signals(build),
        covers=covers,
        found_covers=covers,
        cover_choices=SqlCoverChoices(build.session),
        saved_covers=EditorialSavedCovers(build.session),
        queue=SqlQueueControl(build.session, deferred=True),
        backlog=SqlBacklogStore(build.session),
        dead_letters=SqlDeadLetterRuns(build.session),
        boosts=SqlBoostStore(build.session),
        boost_limits=limits_from(build.settings),
        pauser=SettingsCampaignPauser(build.settings),
        carousel_retrier=QueueCarouselRetrier(build.session, build.engine_factory),
        reposts=SqlRepostStore(build.session),
        repost_metrics=SnapshotMetrics(build.session),
    )
    return OwnerActionService(deps)


def _schedule_signals(build: OwnerActionBuild) -> SqlScheduleSignals:
    """The picker's audience (Graph, cached daily) and post engagement."""
    return SqlScheduleSignals(
        ScheduleSignalsConfig(
            session=build.session,
            clock=SystemClock(),
            audience=build_audience_gateway(build.settings),
            ig_user_id=build.settings.meta_ig_user_id,
        )
    )
