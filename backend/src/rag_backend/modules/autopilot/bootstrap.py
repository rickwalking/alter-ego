"""Composition root for the autopilot module — manual constructor injection.

The inbound edge creates the request-scoped session (the unit of work) and
passes it here. This module does not look up a global container (ADR-0009 §9).
The app factory supplies the editorial engine factory for the worker tick.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.autopilot_start import (
    DEFAULT_START_SPACING_MINUTES,
)
from rag_backend.domain.constants.slide_fix import (
    AUTOFIX_ESCALATION_ATTEMPTS,
    AUTOFIX_MODEL_ATTEMPTS,
    PERSONA_UNSCORED_MAX_TICKS,
)
from rag_backend.domain.protocols.social import SocialPublisher
from rag_backend.infrastructure.config.settings import Settings, get_settings
from rag_backend.modules.autopilot.application.manual_publish import (
    ManualInstagramPublish,
)
from rag_backend.modules.autopilot.application.publish_job import (
    InstagramPublishJob,
    PublishJobDependencies,
    SystemClock,
)
from rag_backend.modules.autopilot.application.runner import (
    AutopilotRunner,
    RunnerDependencies,
)
from rag_backend.modules.autopilot.application.service import AutopilotService
from rag_backend.modules.autopilot.application.signal_cache import SignalBundleCache
from rag_backend.modules.autopilot.application.signals_service import (
    SignalsService,
    SignalsServiceDependencies,
)
from rag_backend.modules.autopilot.application.start_spacing import StartSpacing
from rag_backend.modules.autopilot.application.story_step import (
    InstagramStoryStep,
    StoryDependencies,
)
from rag_backend.modules.autopilot.bootstrap_schedule import (
    scheduled_publish_sweep,
    site_scheduled_publish_sweep,
)
from rag_backend.modules.autopilot.constants import (
    COLLECTOR_TIMEOUT_SECONDS,
    DEFAULT_DAILY_CAP,
    SIGNAL_CACHE_TTL_SECONDS,
)
from rag_backend.modules.autopilot.domain.cover_limit import CoverLimitNotifier
from rag_backend.modules.autopilot.domain.ports import RecordServedUrls
from rag_backend.modules.autopilot.domain.publish import (
    ManualPublishCommand,
    ManualPublishOutcome,
)
from rag_backend.modules.autopilot.domain.signals import SignalsBundle
from rag_backend.modules.autopilot.infrastructure.carousel_source import (
    PublishingCarouselSource,
)
from rag_backend.modules.autopilot.infrastructure.collectors.factory import (
    CollectorBuildConfig,
    build_collectors,
)
from rag_backend.modules.autopilot.infrastructure.instagram_gateway import gateway_for
from rag_backend.modules.autopilot.infrastructure.intake_store import (
    SqlAlchemyTopicIntakeStore,
)
from rag_backend.modules.autopilot.infrastructure.publish_claims import (
    SqlPublishClaims,
)
from rag_backend.modules.autopilot.infrastructure.publish_notifier import (
    OutboxPublishNotifier,
)
from rag_backend.modules.autopilot.infrastructure.ready_notifier import (
    OutboxReadyNotifier,
)
from rag_backend.modules.autopilot.infrastructure.repository import (
    SqlAlchemyAutopilotRepository,
)
from rag_backend.modules.autopilot.infrastructure.run_recovery_store import (
    SqlRunRecoveryStore,
)
from rag_backend.modules.autopilot.infrastructure.start_history import (
    SqlStartHistory,
)
from rag_backend.modules.autopilot.infrastructure.story_gateway import (
    story_gateway_for,
)
from rag_backend.modules.autopilot.infrastructure.story_media import (
    PublishingStoryMedia,
)
from rag_backend.modules.autopilot.infrastructure.story_store import SqlStoryStore

if TYPE_CHECKING:
    from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
        EngineFactory,
    )


@dataclass(frozen=True, kw_only=True)
class AutopilotBootstrapDeps:
    """Request-scoped wiring supplied by the inbound edge."""

    session: AsyncSession


def bootstrap_module(deps: AutopilotBootstrapDeps) -> AutopilotService:
    """Wire the repository to the application service for this session."""
    return AutopilotService(
        SqlAlchemyAutopilotRepository(deps.session),
        SqlPublishClaims(deps.session),
    )


@dataclass(frozen=True, kw_only=True)
class ManualInstagramPublishRequest:
    """Route inputs for one idempotent manual Instagram publish."""

    session: AsyncSession
    publisher: SocialPublisher
    project_id: str
    caption: str
    image_urls: tuple[str, ...]
    public_base_url: str


@dataclass(frozen=True, kw_only=True)
class InstagramTickConfig:
    """Worker-tick wiring. The session arrives on each tick."""

    publisher: SocialPublisher
    public_base_url: str


class InstagramPublishTickAdapter:
    """One publishing run per worker tick, on the tick's session."""

    def __init__(self, config: InstagramTickConfig) -> None:
        self._config = config

    async def tick(self, db: AsyncSession) -> int:
        """Release due scheduled runs, publish or resume at most one run, then
        publish the due site schedules (carousels without a run).

        The due runs become ``publishing`` first, so the publish job
        posts them on this same tick.
        """
        base_url = self._config.public_base_url
        due = await scheduled_publish_sweep(db, base_url).tick()
        published = await _job(db, self._config.publisher, base_url).tick()
        manual = ManualInstagramPublish(_job_deps(db, self._config.publisher, base_url))
        site = await site_scheduled_publish_sweep(db, manual, base_url).tick()
        return due + published + site


def build_instagram_publish_tick(
    config: InstagramTickConfig,
) -> InstagramPublishTickAdapter:
    """Build the worker collaborator from the process-wide publisher."""
    return InstagramPublishTickAdapter(config)


async def manual_instagram_publish(
    request: ManualInstagramPublishRequest,
) -> ManualPublishOutcome:
    """Run the publish job for the owner route, including the post-id short circuit."""
    deps = _job_deps(request.session, request.publisher, request.public_base_url)
    command = ManualPublishCommand(
        project_id=request.project_id,
        caption=request.caption,
        image_urls=request.image_urls,
    )
    return await ManualInstagramPublish(deps).publish(command)


def _job(
    session: AsyncSession,
    publisher: SocialPublisher,
    public_base_url: str,
) -> InstagramPublishJob:
    return InstagramPublishJob(_job_deps(session, publisher, public_base_url))


def _job_deps(
    session: AsyncSession,
    publisher: SocialPublisher,
    public_base_url: str,
) -> PublishJobDependencies:
    repo = SqlAlchemyAutopilotRepository(session)
    return PublishJobDependencies(
        runs=repo,
        source=PublishingCarouselSource(session, public_base_url),
        gateway=gateway_for(publisher),
        notifier=OutboxPublishNotifier(session),
        clock=SystemClock(),
        checkpoint=repo,
        claims=SqlPublishClaims(session),
        story=_story_step(session, publisher, public_base_url),
    )


def _story_step(
    session: AsyncSession,
    publisher: SocialPublisher,
    public_base_url: str,
) -> InstagramStoryStep | None:
    """The Story step, only for the real Graph publisher."""
    gateway = story_gateway_for(publisher)
    if gateway is None:
        return None
    return InstagramStoryStep(
        StoryDependencies(
            store=SqlStoryStore(session),
            media=PublishingStoryMedia(session, public_base_url),
            gateway=gateway,
            checkpoint=SqlAlchemyAutopilotRepository(session),
            clock=SystemClock(),
        )
    )


_bundle_cache: SignalBundleCache | None = None


def default_signals_service() -> SignalsService:
    """Process-wide signals service. The cache is shared across requests."""
    global _bundle_cache
    if _bundle_cache is None:
        _bundle_cache = SignalBundleCache(SystemClock(), SIGNAL_CACHE_TTL_SECONDS)
    settings = get_settings()
    deps = SignalsServiceDependencies(
        collectors=build_collectors(_collector_config(settings)),
        clock=SystemClock(),
        cache=_bundle_cache,
        timeout_seconds=COLLECTOR_TIMEOUT_SECONDS,
    )
    return SignalsService(deps)


async def remember_served_signal_urls(
    session: AsyncSession,
    bundle: SignalsBundle,
    served_at: datetime,
) -> None:
    """Persist the bundle's URLs so topic intake can allowlist them for 6 hours."""
    store = SqlAlchemyTopicIntakeStore(session)
    urls = tuple(signal.url for signal in bundle.signals)
    await store.record_served_urls(RecordServedUrls(urls=urls, served_at=served_at))
    await store.commit()


@dataclass(frozen=True, kw_only=True)
class AutopilotTickConfig:
    """Worker-tick wiring for the editorial runner. The session arrives per tick.

    ``cover_consent`` is ``AUTOPILOT_COVER_CONSENT``: the owner's standing consent
    to one automatic cover generation per fresh carousel from their library photos.
    ``persona_id`` is ``AUTOPILOT_PERSONA_ID`` (``""`` = the persona named "Pedro");
    ``autofix_attempts``, ``autofix_escalation_attempts`` and
    ``persona_unscored_max_ticks`` come from ``AUTOPILOT_AUTOFIX_ATTEMPTS``,
    ``AUTOPILOT_AUTOFIX_ESCALATION_ATTEMPTS`` and
    ``AUTOPILOT_PERSONA_UNSCORED_MAX_TICKS``; ``start_spacing_minutes`` from
    ``AUTOPILOT_START_SPACING_MINUTES``; ``daily_cap`` from ``AUTOPILOT_DAILY_CAP``.
    ``checkpointer`` is the LangGraph checkpointer a GrokBot cover on an approved
    carousel reopens the final review on (None: such a cover is refused).
    """

    owner_user_id: str
    engine_factory: EngineFactory
    stale_after_seconds: int
    notifier_configured: bool = True
    cover_consent: bool = False
    persona_id: str = ""
    autofix_attempts: int = AUTOFIX_MODEL_ATTEMPTS
    autofix_escalation_attempts: int = AUTOFIX_ESCALATION_ATTEMPTS
    persona_unscored_max_ticks: int = PERSONA_UNSCORED_MAX_TICKS
    start_spacing_minutes: int = DEFAULT_START_SPACING_MINUTES
    daily_cap: int = DEFAULT_DAILY_CAP
    checkpointer: object | None = None
    cover_limit_notice: CoverLimitNotifier | None = None


class AutopilotRunnerTickAdapter:
    """One autopilot run step per worker tick, on the tick's session."""

    def __init__(self, config: AutopilotTickConfig) -> None:
        self._config = config

    async def tick(self, db: AsyncSession) -> int:
        """Advance at most one run. Returns 1 when a run was touched."""
        return await AutopilotRunner(runner_dependencies(db, self._config)).tick()


def build_autopilot_runner_tick(
    config: AutopilotTickConfig,
) -> AutopilotRunnerTickAdapter:
    """Build the worker collaborator. The engine is constructed on each tick."""
    return AutopilotRunnerTickAdapter(config)


def runner_dependencies(
    session: AsyncSession,
    config: AutopilotTickConfig,
) -> RunnerDependencies:
    """The runner's ports on ``session`` (the worker tick and the queue bridge)."""
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.modules.autopilot.infrastructure.carousel_settler import (
        carousel_settler,
    )
    from rag_backend.modules.autopilot.infrastructure.content_autofixer import (
        AutofixerConfig,
        InProcessContentAutofixer,
    )
    from rag_backend.modules.autopilot.infrastructure.cover_autostart import (
        EditorialAutoCoverScheduler,
    )
    from rag_backend.modules.autopilot.infrastructure.cover_images import (
        cover_switcher,
    )
    from rag_backend.modules.autopilot.infrastructure.cover_offers import cover_offers
    from rag_backend.modules.autopilot.infrastructure.editorial_driver import (
        EditorialDriverConfig,
        InProcessEditorialDriver,
    )
    from rag_backend.modules.autopilot.infrastructure.project_inputs import (
        SqlProjectInputs,
    )
    from rag_backend.modules.autopilot.infrastructure.saved_covers import (
        EditorialSavedCovers,
    )

    repo = SqlAlchemyAutopilotRepository(session)
    auto_cover = EditorialAutoCoverScheduler(
        lambda: get_session_maker()(),
        consent=config.cover_consent,
        limit_notice=config.cover_limit_notice,
    )
    driver = InProcessEditorialDriver(
        EditorialDriverConfig(
            session=session,
            engine_factory=config.engine_factory,
            clock=SystemClock(),
            stale_after_seconds=config.stale_after_seconds,
        )
    )
    autofixer = InProcessContentAutofixer(
        AutofixerConfig(
            session=session,
            engine_factory=config.engine_factory,
            autofix_attempts=config.autofix_attempts,
            autofix_escalation_attempts=config.autofix_escalation_attempts,
            persona_unscored_max_ticks=config.persona_unscored_max_ticks,
        )
    )
    return RunnerDependencies(
        runs=repo,
        topics=repo,
        editorial=driver,
        notices=OutboxReadyNotifier(session),
        recovery=SqlRunRecoveryStore(session),
        owner_user_id=config.owner_user_id,
        inputs=SqlProjectInputs(session, config.persona_id),
        notifier_configured=config.notifier_configured,
        autofix=autofixer,
        gate_repair=autofixer,
        slide_fix=autofixer,
        covers=cover_offers(session),
        saved_covers=EditorialSavedCovers(session),
        cover_switch=cover_switcher(session, config.checkpointer),
        auto_cover=auto_cover,
        cover_apply=auto_cover,
        spacing=StartSpacing(
            starts=SqlStartHistory(session),
            clock=SystemClock(),
            minimum=timedelta(minutes=config.start_spacing_minutes),
        ),
        carousels=carousel_settler(session),
    )


def notifier_is_configured(token: str, chat_id: str) -> bool:
    """True when both Telegram settings are non-empty."""
    return bool(token.strip() and chat_id.strip())


def _collector_config(settings: Settings) -> CollectorBuildConfig:
    return CollectorBuildConfig(
        x_resolver=settings.autopilot_x_resolver,
        x_mirror_host=settings.autopilot_x_mirror_host,
        github_token=settings.github_token.get_secret_value(),
    )
