"""Tell the owner, once a month, that a monthly limit stopped automatic covers.

The month is claimed and committed before the message is sent, so another process
or a restart never sends a second one. A message Telegram certainly did not take
gives the claim back, and the next refusal tries again. When the answer was lost
the message may have arrived, so the claim stays.
"""

from __future__ import annotations

import structlog

from rag_backend.modules.autopilot.cover_constants import (
    LOG_COVER,
    LOG_COVER_LIMIT_NOTICE_FAILED,
    LOG_COVER_LIMIT_NOTICE_UNKNOWN,
    LOG_COVER_LIMIT_NOTIFIED,
)
from rag_backend.modules.autopilot.domain.cover_limit import (
    CoverLimitClaims,
    CoverLimitMessenger,
    CoverLimitRefusal,
    cover_limit_key,
    cover_limit_text,
)
from rag_backend.modules.autopilot.domain.exceptions import (
    TelegramDeliveryError,
    TelegramDeliveryUnknownError,
)

logger = structlog.get_logger()


class CoverLimitNotice:
    """``CoverLimitNotifier`` over a claim store and a messenger."""

    def __init__(
        self, claims: CoverLimitClaims, messenger: CoverLimitMessenger
    ) -> None:
        self._claims = claims
        self._messenger = messenger

    async def refused(self, refusal: CoverLimitRefusal) -> None:
        """Send the month's notice if nobody did; every failure is only logged."""
        try:
            await self._notify(refusal)
        except Exception as exc:
            logger.warning(
                LOG_COVER,
                outcome=LOG_COVER_LIMIT_NOTICE_FAILED,
                error=type(exc).__name__,
            )

    async def _notify(self, refusal: CoverLimitRefusal) -> None:
        key = cover_limit_key(refusal)
        if not await self._claims.claim(key, refusal.moment):
            return
        try:
            await self._messenger.send(cover_limit_text(refusal))
        except TelegramDeliveryUnknownError:
            logger.warning(LOG_COVER, outcome=LOG_COVER_LIMIT_NOTICE_UNKNOWN)
            return
        except TelegramDeliveryError:
            await self._claims.release(key)
            raise
        logger.info(LOG_COVER, outcome=LOG_COVER_LIMIT_NOTIFIED, limit=refusal.limit)


__all__ = ["CoverLimitNotice"]
