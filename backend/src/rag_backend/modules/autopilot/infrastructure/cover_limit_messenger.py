"""Sends the monthly cover limit notice to the owner's Telegram chat.

The run waits for this send, so a rate limit is never slept on: it counts as not
sent, and the next refusal tries again.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

import httpx

from rag_backend.modules.autopilot.domain.exceptions import TelegramRateLimitedError
from rag_backend.modules.autopilot.domain.notify import StatusNotice
from rag_backend.modules.autopilot.infrastructure.telegram_notifier import (
    TelegramClientConfig,
    TelegramNotifier,
)
from rag_backend.modules.autopilot.notify_constants import (
    DETAIL_RATE_LIMITED,
    TELEGRAM_HTTP_TIMEOUT_SECONDS,
)

_NO_RUN_ID = UUID(int=0)


@dataclass(frozen=True)
class _NoWait:
    """A ``Sleeper`` that gives up instead of holding the run."""

    detail: str = DETAIL_RATE_LIMITED

    async def sleep(self, seconds: float) -> None:
        del seconds
        raise TelegramRateLimitedError(self.detail)


@dataclass(frozen=True, kw_only=True)
class TelegramCoverLimitMessenger:
    """``CoverLimitMessenger`` over the autopilot's notifier."""

    token: str = field(repr=False)
    chat_id: str

    async def send(self, text: str) -> None:
        """One ``sendMessage``; raises ``TelegramDeliveryError`` when not accepted."""
        async with httpx.AsyncClient(timeout=TELEGRAM_HTTP_TIMEOUT_SECONDS) as client:
            notifier = TelegramNotifier(
                TelegramClientConfig(token=self.token, sleeper=_NoWait(), client=client)
            )
            await notifier.send_status(
                StatusNotice(
                    chat_id=self.chat_id, run_id=_NO_RUN_ID, text=text, keyboard=None
                )
            )


__all__ = ["TelegramCoverLimitMessenger"]
