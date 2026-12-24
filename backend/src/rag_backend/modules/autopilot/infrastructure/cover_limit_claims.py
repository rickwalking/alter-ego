"""Once-only claims of the monthly cover limit notice.

A claim is a row of ``autopilot_notify_cursor`` under its own name, next to the
notifier's position (which is read by name and never sees it). The primary key
lets exactly one process insert a month's claim.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.autopilot.cover_constants import COVER_LIMIT_CLAIM_EVENT
from rag_backend.modules.autopilot.infrastructure.models import NotifyCursorModel


class SqlCoverLimitClaims:
    """``CoverLimitClaims``, each call committed on its own session."""

    def __init__(
        self, sessions: Callable[[], AbstractAsyncContextManager[AsyncSession]]
    ) -> None:
        self._sessions = sessions

    async def claim(self, key: str, moment: datetime) -> bool:
        """Insert the row; False when the month was already claimed."""
        async with self._sessions() as session:
            session.add(
                NotifyCursorModel(
                    name=key, created_at=moment, event_id=COVER_LIMIT_CLAIM_EVENT
                )
            )
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                return False
            return True

    async def release(self, key: str) -> None:
        """Delete the row, so the next refusal claims the month again."""
        async with self._sessions() as session:
            await session.execute(
                delete(NotifyCursorModel).where(NotifyCursorModel.name == key)
            )
            await session.commit()


__all__ = ["SqlCoverLimitClaims"]
