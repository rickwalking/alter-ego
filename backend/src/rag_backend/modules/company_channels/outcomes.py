"""Write how one attempt to post went, while its claim still holds the row."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.domain.constants.instagram_publish import (
    ERR_INSTAGRAM_CONTAINER_FAILED,
)
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.company_channels.constants import (
    ATTEMPTS,
    ERR_BEING_PUBLISHED,
    LOG_POST_FAILED,
    RETRY_AFTER,
    STATE_FAILED,
    STATE_PUBLISHED,
    STATE_WAITING,
)
from rag_backend.modules.company_channels.domain.answers import TOKEN_PROBLEMS
from rag_backend.modules.company_channels.domain.errors import ChannelError
from rag_backend.modules.company_channels.infrastructure.channel_rows import (
    change_while_sealed,
    channel_of,
)
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    Claim,
    change_publication,
    held_by,
    publication_of,
)

logger = get_logger()

_PICTURES_CLOSED: dict[str, object] = {"pictures_key": None, "pictures_until": None}


@dataclass(frozen=True)
class Outcomes:
    """What one claim may write. Without the claim nothing is written."""

    sessions: async_sessionmaker[AsyncSession]
    claim: Claim

    async def keep(self, values: dict[str, object]) -> None:
        """Store what a later attempt needs, before the next call to Instagram.

        Raises when another worker holds the post by now, so this one goes no further.
        """
        if not await self._write(values):
            raise ChannelError(ERR_BEING_PUBLISHED)

    async def published(self, post_id: str) -> None:
        """The post is out."""
        await self._write({
            "state": STATE_PUBLISHED,
            "post_id": post_id,
            "published_at": datetime.now(UTC),
            "problem": None,
            **_PICTURES_CLOSED,
        })

    async def fail(self, code: str) -> None:
        """End it with a reason; a person may ask for it again."""
        logger.warning(LOG_POST_FAILED, project_id=self.claim.project_id, code=code)
        await self._write({"state": STATE_FAILED, "problem": code, **_PICTURES_CLOSED})
        if code in TOKEN_PROBLEMS:
            await self._tell_connection(code)

    async def refused(self, graph_code: str, code: str) -> None:
        """Instagram said no; a container it gave up on is not used again."""
        if graph_code == ERR_INSTAGRAM_CONTAINER_FAILED:
            await self._write({"container_id": None, "container_at": None})
        await self.fail(code)

    async def later(self, code: str) -> None:
        """Try again in a while, unless it was the last attempt."""
        async with self.sessions() as session:
            claim = self.claim
            row = await publication_of(session, claim.project_id, claim.slot.channel)
        attempts = ATTEMPTS if row is None else row.attempts
        if attempts >= ATTEMPTS:
            await self.fail(code)
            return
        due_at = datetime.now(UTC) + RETRY_AFTER[max(attempts, 1) - 1]
        await self._write({"state": STATE_WAITING, "due_at": due_at, "problem": code})

    async def _write(self, values: dict[str, object]) -> bool:
        async with self.sessions() as session:
            done = await change_publication(session, held_by(self.claim), values)
            await session.commit()
        return done

    async def _tell_connection(self, code: str) -> None:
        """Mark the connection, so the company is asked to connect again."""
        async with self.sessions() as session:
            row = await channel_of(session, self.claim.slot)
            if row is not None:
                await change_while_sealed(session, row, {"problem": code})
                await session.commit()


__all__ = ["Outcomes"]
