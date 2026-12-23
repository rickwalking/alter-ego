"""Worker wiring for the slide-1 cover: the unused-cover sweep, the limit notice."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot.application.cover_limit_notice import (
    CoverLimitNotice,
)
from rag_backend.modules.autopilot.application.cover_sweep import (
    CoverSweepDependencies,
    CoverSweepService,
)
from rag_backend.modules.autopilot.application.publish_job import SystemClock
from rag_backend.modules.autopilot.infrastructure.cover_images import (
    EditorialCoverImages,
)
from rag_backend.modules.autopilot.infrastructure.cover_limit_claims import (
    SqlCoverLimitClaims,
)
from rag_backend.modules.autopilot.infrastructure.cover_limit_messenger import (
    TelegramCoverLimitMessenger,
)
from rag_backend.modules.autopilot.infrastructure.cover_store import SqlCoverAssetStore


def cover_sweep(db: AsyncSession) -> CoverSweepService:
    """The sweep of unused covers on the tick's session."""
    return CoverSweepService(
        CoverSweepDependencies(
            covers=SqlCoverAssetStore(db),
            images=EditorialCoverImages(db),
            clock=SystemClock(),
        )
    )


def cover_limit_notice(token: str, chat_id: str) -> CoverLimitNotice | None:
    """The monthly limit notice; None without a bot token or an owner chat."""
    bot, chat = token.strip(), chat_id.strip()
    if not bot or not chat:
        return None
    return CoverLimitNotice(
        SqlCoverLimitClaims(lambda: get_session_maker()()),
        TelegramCoverLimitMessenger(token=bot, chat_id=chat),
    )


__all__ = ["cover_limit_notice", "cover_sweep"]
