"""The autopilot's auto-cover step: the consent gate in front of the facade.

The runner asks for one cover generation when a queued run starts a fresh
carousel. Without the owner's recorded consent (the ``AUTOPILOT_COVER_CONSENT``
switch) the step skips and logs before any photo is even read — none leaves
the app. The generation runs on its own session, so a failure can never break
the tick's session: the run is never affected by the cover. A refusal by a
monthly limit puts the least used saved cover on slide 1, when there is one, and
goes to ``limit_notice`` (None without Telegram).

``apply_cover`` (the runner, at each gate before it resumes) puts the
succeeded cover on slide 1 under the same consent; the editorial selection
writes on its own sessions and a crash is logged, never raised.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.autopilot.cover_constants import (
    ACTION_APPLY_COVER,
    ACTION_SAVED_COVER,
    LOG_COVER,
    LOG_COVER_AUTO_SKIPPED,
    LOG_COVER_AUTO_STARTED,
    LOG_COVER_SAVED_USED,
    SKIP_COVER_NO_CONSENT,
)
from rag_backend.modules.autopilot.domain.cover_limit import (
    CoverLimitNotifier,
    CoverLimitRefusal,
)
from rag_backend.modules.editorial.public import (
    AutoCoverOutcome,
    MonthlyCoverLimit,
    schedule_autopilot_cover,
    select_cover_at_gate,
    use_least_used_cover,
)

logger = structlog.get_logger()


class EditorialAutoCoverScheduler:
    """``AutoCoverScheduler`` and ``AutoCoverApplier``, both consent-gated."""

    def __init__(
        self,
        sessions: Callable[[], AsyncSession],
        *,
        consent: bool,
        limit_notice: CoverLimitNotifier | None = None,
    ) -> None:
        self._sessions = sessions
        self._consent = consent
        self._limit_notice = limit_notice

    async def start_cover(self, project_id: str) -> None:
        """Schedule the carousel's cover, or skip with a logged reason.

        The moment is read before the request, so a refusal at the turn of the
        month is never reported as the new month's.
        """
        if not self._consent:
            _log_skip(project_id, SKIP_COVER_NO_CONSENT)
            return
        moment = datetime.now(UTC)
        outcome = await self._run(project_id)
        if outcome is None:
            return
        if not outcome.scheduled:
            _log_skip(project_id, outcome.reason)
            if outcome.monthly_limit is not None:
                await self._use_saved_cover(project_id)
                await self._tell_owner(outcome.monthly_limit, moment)
            return
        logger.info(
            LOG_COVER,
            outcome=LOG_COVER_AUTO_STARTED,
            project_id=project_id,
            generation_id=outcome.generation_id,
        )

    async def apply_cover(self, project_id: str) -> bool:
        """True when slide 1 just took the succeeded cover; False otherwise."""
        if not self._consent:
            return False
        try:
            return await select_cover_at_gate(self._sessions, project_id)
        except Exception:
            logger.exception(
                LOG_COVER, action=ACTION_APPLY_COVER, project_id=project_id
            )
            return False

    async def _use_saved_cover(self, project_id: str) -> None:
        """Slide 1 takes the least used saved cover; the photo stays without one."""
        try:
            asset_id = await use_least_used_cover(self._sessions, project_id)
        except Exception:
            logger.exception(
                LOG_COVER, action=ACTION_SAVED_COVER, project_id=project_id
            )
            return
        if asset_id is None:
            return
        logger.info(
            LOG_COVER,
            outcome=LOG_COVER_SAVED_USED,
            project_id=project_id,
            asset_id=str(asset_id),
        )

    async def _tell_owner(self, limit: MonthlyCoverLimit, moment: datetime) -> None:
        """The month's notice, once."""
        if self._limit_notice is None:
            return
        await self._limit_notice.refused(
            CoverLimitRefusal(
                owner_id=limit.owner_id,
                limit=limit.limit,
                counts_attempts=limit.counts_attempts,
                moment=moment,
            )
        )

    async def _run(self, project_id: str) -> AutoCoverOutcome | None:
        """The facade call on its own session; None when it crashed."""
        try:
            async with self._sessions() as session:
                return await schedule_autopilot_cover(session, project_id)
        except Exception:
            logger.exception(
                LOG_COVER, outcome=LOG_COVER_AUTO_SKIPPED, project_id=project_id
            )
            return None


def _log_skip(project_id: str, reason: str) -> None:
    logger.info(
        LOG_COVER,
        outcome=LOG_COVER_AUTO_SKIPPED,
        reason=reason,
        project_id=project_id,
    )


__all__ = ["EditorialAutoCoverScheduler"]
