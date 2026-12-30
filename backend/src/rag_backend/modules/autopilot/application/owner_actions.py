"""Owner button presses and rework text become exactly-once run transitions.

Rework stays in ``awaiting_owner`` until the feedback text arrives. The
text then moves the run to ``reworking`` and queues phase and feedback on
the row; the worker runner applies the revise, so the webhook never runs
LLM regeneration (QA r1 H4). Replies are buffered and sent only after the
caller commits (``deliver``), or dropped after a rollback (``discard``).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from uuid import UUID

import structlog

from rag_backend.modules.autopilot.application.boost_actions import BoostOwnerActions
from rag_backend.modules.autopilot.application.carousel_retry_actions import (
    CarouselRetryOwnerActions,
)
from rag_backend.modules.autopilot.application.cover_actions import CoverOwnerActions
from rag_backend.modules.autopilot.application.deferred_replies import (
    DeferredOwnerMessenger,
)
from rag_backend.modules.autopilot.application.found_cover_actions import (
    FoundCoverChoices,
)
from rag_backend.modules.autopilot.application.owner_action_helpers import (
    choice_deps,
    delivery_of,
    pending_of,
    prompt_of,
)
from rag_backend.modules.autopilot.application.owner_replies import OwnerReplies
from rag_backend.modules.autopilot.application.owner_steps import (
    AUTOFIX_STEP,
    REJECT_STEP,
    RETRY_STEP,
    REWORK_STEP,
    OwnerStep,
)
from rag_backend.modules.autopilot.application.publish_choice import (
    CHOICE_KINDS,
    PublishChoiceActions,
)
from rag_backend.modules.autopilot.application.queue_actions import QueueOwnerActions
from rag_backend.modules.autopilot.application.repost_actions import RepostOwnerActions
from rag_backend.modules.autopilot.application.repost_tick_ports import (
    OriginalMetrics,
)
from rag_backend.modules.autopilot.application.schedule_steps import is_schedule_reply
from rag_backend.modules.autopilot.application.thesis_actions import (
    ThesisOwnerActions,
    is_thesis_pending,
)
from rag_backend.modules.autopilot.domain.autofix import ContentAutofixer
from rag_backend.modules.autopilot.domain.backlog import BacklogStore
from rag_backend.modules.autopilot.domain.boost import BoostStore, CampaignPauser
from rag_backend.modules.autopilot.domain.boost_policy import BoostLimits
from rag_backend.modules.autopilot.domain.callback_parse import (
    ParsedCallback,
    parse_callback,
)
from rag_backend.modules.autopilot.domain.carousel_retry import CarouselRetrier
from rag_backend.modules.autopilot.domain.cover_ports import (
    CoverChoiceStore,
    CoverOffers,
)
from rag_backend.modules.autopilot.domain.dead_letter import DeadLetterRuns
from rag_backend.modules.autopilot.domain.gate import (
    EditorialDriver,
)
from rag_backend.modules.autopilot.domain.messages import (
    InlineKeyboard,
    rework_phase_keyboard,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TransitionCommand,
)
from rag_backend.modules.autopilot.domain.owner_ports import (
    CarouselReleaser,
    OwnerMessenger,
    PendingReworkStore,
    UpdateClaimStore,
)
from rag_backend.modules.autopilot.domain.ports import (
    AutopilotRunRepository,
    CarouselPublishSource,
    Clock,
    TopicCandidateRepository,
)
from rag_backend.modules.autopilot.domain.queue_position import QueueControl
from rag_backend.modules.autopilot.domain.recovery import ReworkIntent, RunRecoveryStore
from rag_backend.modules.autopilot.domain.repost_ports import RepostStore
from rag_backend.modules.autopilot.domain.saved_cover import SavedCoverShelf
from rag_backend.modules.autopilot.domain.schedule_ports import ScheduleSignalsSource
from rag_backend.modules.autopilot.domain.webhook_update import WebhookUpdate, is_owner
from rag_backend.modules.autopilot.recovery_constants import NO_RETRY_REASONS
from rag_backend.modules.autopilot.schedule_constants import PUBLISH_MODE_NOW
from rag_backend.modules.autopilot.webhook_constants import (
    ANSWER_ALREADY,
    ANSWER_FIXING,
    ANSWER_MAY_BE_LIVE,
    ANSWER_NOTHING_TO_FIX,
    ANSWER_REJECTED,
    ANSWER_RETRY,
    ANSWER_UNKNOWN,
    AUTOFIX_REWORK_PHASE,
    KIND_CALLBACK,
    KIND_FIX,
    KIND_IGNORED,
    KIND_MESSAGE,
    KIND_PHASE,
    KIND_REJECT,
    KIND_RETRY,
    KIND_REWORK,
    LOG_WEBHOOK,
    TEXT_ALREADY,
    TEXT_CHOOSE_PHASE,
    TEXT_FORCE_REPLY,
    TEXT_MAY_BE_LIVE,
    TEXT_REJECTED,
    TEXT_RETRY,
    TEXT_REWORKING,
    TEXT_SUPERSEDED,
)

logger = structlog.get_logger()

_Handler = Callable[
    ["OwnerActionService", WebhookUpdate, ParsedCallback],
    Awaitable[None],
]


@dataclass(frozen=True, kw_only=True)
class OwnerActionDeps:
    """Collaborators for one webhook request. The session is already bound.

    - ``carousels`` skips a second approve after a cancelled schedule.
    - ``default_publish``: ``now`` offers publish-now or a schedule; ``next_slot``
      schedules directly.
    - Without ``autofix`` every "Fix issues" tap answers "Nothing to fix".
    - ``topics`` holds the POV draft thesis on the topic candidate.
    - ``schedule_signals`` gives the schedule picker audience and post engagement.
    - ``covers`` / ``cover_choices`` are the GrokBot cover offer and the owner's
      slide-1 choice; ``saved_covers`` are the covers of earlier carousels and
      ``found_covers`` the ones a run finds itself.
    - ``queue``, ``backlog`` and ``dead_letters`` serve the queue buttons.
    - ``carousel_retrier`` runs "Tentar de novo" on an escalated run's carousel.
    """

    runs: AutopilotRunRepository
    updates: UpdateClaimStore
    pending: PendingReworkStore
    editorial: EditorialDriver
    release: CarouselReleaser
    messenger: OwnerMessenger
    recovery: RunRecoveryStore
    clock: Clock
    owner_chat_id: str
    owner_user_id: str = ""
    carousels: CarouselPublishSource | None = None
    default_publish: str = PUBLISH_MODE_NOW
    autofix: ContentAutofixer | None = None
    topics: TopicCandidateRepository | None = None
    schedule_signals: ScheduleSignalsSource | None = None
    covers: CoverOffers | None = None
    found_covers: FoundCoverChoices | None = None
    cover_choices: CoverChoiceStore | None = None
    saved_covers: SavedCoverShelf | None = None
    queue: QueueControl | None = None
    backlog: BacklogStore | None = None
    dead_letters: DeadLetterRuns | None = None
    boosts: BoostStore | None = None
    boost_limits: BoostLimits | None = None
    pauser: CampaignPauser | None = None
    carousel_retrier: CarouselRetrier | None = None
    reposts: RepostStore | None = None
    repost_metrics: OriginalMetrics | None = None


class OwnerActionService(
    ThesisOwnerActions,
    CoverOwnerActions,
    QueueOwnerActions,
    BoostOwnerActions,
    CarouselRetryOwnerActions,
    RepostOwnerActions,
):
    """Apply one claimed update. A second delivery of the same id does nothing."""

    def __init__(self, deps: OwnerActionDeps) -> None:
        self._deps = deps
        self._replies = DeferredOwnerMessenger(deps.messenger)
        self._out = OwnerReplies(self._replies)
        self._choice = PublishChoiceActions(choice_deps(deps), self._out)

    async def deliver(self) -> int:
        """Publish queue notices and replies after the commit."""
        if self._deps.queue is not None:
            await self._deps.queue.deliver_notifications()
        delivered = await self._replies.deliver()
        await self._deliver_retries()
        return delivered

    def discard(self) -> int:
        """Drop queue notices and replies after a rollback."""
        if self._deps.queue is not None:
            self._deps.queue.discard_notifications()
        self._discard_retries()
        return self._replies.discard()

    async def handle(self, update: WebhookUpdate) -> None:
        """Dedupe, allowlist, then dispatch. Non-owners leave every run unchanged."""
        claimed = await self._deps.updates.claim_update(
            delivery_of(update, self._deps.clock)
        )
        if not claimed or update.kind == KIND_IGNORED:
            return
        if not is_owner(update.actor_id, self._deps.owner_chat_id):
            logger.info(LOG_WEBHOOK, update_id=update.update_id, ignored="not_owner")
            return
        if update.kind == KIND_MESSAGE:
            await self._on_text(update)
            return
        if update.kind == KIND_CALLBACK:
            await self._on_callback(update)

    async def _on_callback(self, update: WebhookUpdate) -> None:
        handled = await self._repost_callback(update)
        handled = handled or await self._boost_callback(update)
        handled = handled or await self._thesis_callback(update)
        handled = handled or await self._cover_callback(update)
        handled = handled or await self._queue_callback(update)
        handled = handled or await self._carousel_retry_callback(update)
        if handled:
            return
        parsed = parse_callback(update.data)
        if parsed is None:
            await self._answer(update, ANSWER_UNKNOWN)
            return
        if parsed.kind in CHOICE_KINDS:
            await self._choice.handle(update, parsed)
            return
        handler = _HANDLERS.get(parsed.kind)
        if handler is None:
            await self._answer(update, ANSWER_UNKNOWN)
            return
        await handler(self, update, parsed)

    async def _rework_menu(self, update: WebhookUpdate, parsed: ParsedCallback) -> None:
        run = await self._awaiting(parsed.run_id)
        if run is None:
            await self._finish(update, ANSWER_ALREADY, TEXT_ALREADY)
            return
        await self._answer(update, TEXT_CHOOSE_PHASE)
        await self._edit(
            update,
            TEXT_CHOOSE_PHASE,
            rework_phase_keyboard(run.run_id),
        )

    async def _choose_phase(
        self,
        update: WebhookUpdate,
        parsed: ParsedCallback,
    ) -> None:
        run = await self._awaiting(parsed.run_id)
        if run is None:
            await self._finish(update, ANSWER_ALREADY, TEXT_ALREADY)
            return
        await self._deps.pending.put(pending_of(update, run.run_id, parsed.phase))
        await self._answer(update, TEXT_FORCE_REPLY)
        await self._edit(update, TEXT_FORCE_REPLY, None)
        await self._replies.ask(prompt_of(update))

    async def _reject(self, update: WebhookUpdate, parsed: ParsedCallback) -> None:
        run = await self._awaiting(parsed.run_id)
        if run is None or not await self._to_rejected(run.run_id):
            await self._finish(update, ANSWER_ALREADY, TEXT_ALREADY)
            return
        await self._finish(update, ANSWER_REJECTED, TEXT_REJECTED)

    async def _retry(self, update: WebhookUpdate, parsed: ParsedCallback) -> None:
        run = await self._deps.runs.get(parsed.run_id)
        if run is not None and run.state_reason in NO_RETRY_REASONS:
            await self._finish(update, ANSWER_MAY_BE_LIVE, TEXT_MAY_BE_LIVE)
            return
        moved = await self._retry_publish(parsed.run_id)
        if not moved:
            await self._finish(update, ANSWER_ALREADY, TEXT_ALREADY)
            return
        await self._finish(update, ANSWER_RETRY, TEXT_RETRY)

    async def _fix(self, update: WebhookUpdate, parsed: ParsedCallback) -> None:
        """Queue the deterministic repair; the worker tick runs it."""
        run = await self._awaiting(parsed.run_id)
        if run is None:
            await self._finish(update, ANSWER_ALREADY, TEXT_ALREADY)
            return
        if not await self._fixable(run):
            await self._answer(update, ANSWER_NOTHING_TO_FIX)
            return
        if not await self._apply(run.run_id, AUTOFIX_STEP):
            await self._finish(update, ANSWER_ALREADY, TEXT_ALREADY)
            return
        intent = ReworkIntent(
            run_id=run.run_id, phase=AUTOFIX_REWORK_PHASE, feedback=""
        )
        await self._deps.recovery.queue_rework(intent)
        await self._finish(update, ANSWER_FIXING, TEXT_SUPERSEDED)

    async def _fixable(self, run: AutopilotRun) -> bool:
        if self._deps.autofix is None:
            return False
        issues = await self._deps.autofix.inspect(run.carousel_project_id or "")
        return issues.fixable

    async def _on_text(self, update: WebhookUpdate) -> None:
        feedback = update.text.strip()
        if not feedback or await self._repost_caption_reply(update):
            return
        pending = await self._deps.pending.take(update.actor_id)
        if pending is None:
            return
        if is_thesis_pending(pending):
            await self._thesis_reply(update, pending)
            return
        if is_schedule_reply(pending):
            await self._choice.on_time_text(update, pending)
            return
        run = await self._awaiting(pending.run_id)
        if run is None or not await self._to_reworking(run.run_id):
            await self._tell(update, TEXT_ALREADY)
            return
        intent = ReworkIntent(run_id=run.run_id, phase=pending.phase, feedback=feedback)
        await self._deps.recovery.queue_rework(intent)
        await self._tell(update, TEXT_REWORKING.format(phase=pending.phase))

    async def _awaiting(self, run_id: UUID) -> AutopilotRun | None:
        run = await self._deps.runs.get(run_id)
        if run is None or run.carousel_project_id is None:
            return None
        if run.state is not AutopilotRunState.AWAITING_OWNER:
            return None
        return run

    async def _to_rejected(self, run_id: UUID) -> bool:
        return await self._apply(run_id, REJECT_STEP)

    async def _retry_publish(self, run_id: UUID) -> bool:
        return await self._apply(run_id, RETRY_STEP)

    async def _to_reworking(self, run_id: UUID) -> bool:
        return await self._apply(run_id, REWORK_STEP)

    async def _apply(self, run_id: UUID, step: OwnerStep) -> bool:
        command = TransitionCommand(
            run_id=run_id,
            expected=step.expected,
            new=step.new,
            reason=step.reason,
        )
        return await self._deps.runs.transition(command)

    async def _finish(self, update: WebhookUpdate, answer: str, text: str) -> None:
        await self._out.finish(update, answer, text)

    async def _answer(self, update: WebhookUpdate, text: str) -> None:
        await self._out.answer(update, text)

    async def _edit(
        self,
        update: WebhookUpdate,
        text: str,
        keyboard: InlineKeyboard | None,
    ) -> None:
        await self._out.edit(update, text, keyboard)

    async def _tell(self, update: WebhookUpdate, text: str) -> None:
        await self._out.tell(update, text)


def _handlers() -> dict[str, _Handler]:
    return {
        KIND_REWORK: OwnerActionService._rework_menu,
        KIND_PHASE: OwnerActionService._choose_phase,
        KIND_REJECT: OwnerActionService._reject,
        KIND_RETRY: OwnerActionService._retry,
        KIND_FIX: OwnerActionService._fix,
    }


_HANDLERS = _handlers()
