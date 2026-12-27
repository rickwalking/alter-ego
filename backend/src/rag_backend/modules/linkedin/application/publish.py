"""Ask for a post, and send it once.

A post is claimed before anything goes out, and marked right before LinkedIn is told to
post. A sender that dies before the mark posted nothing; after it, nobody knows, and a
person looks on LinkedIn before trying again.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.modules.linkedin.constants import Problem
from rag_backend.modules.linkedin.domain.models import (
    AnswerLostError,
    Ask,
    Claimed,
    Connection,
    LinkedInProblemError,
    PostKey,
    checked_time,
    refusal_of,
)
from rag_backend.modules.linkedin.domain.ports import (
    Channel,
    Clock,
    Connections,
    Materials,
    Notices,
    Posts,
)


@dataclass(frozen=True, kw_only=True)
class PostDesk:
    """What asking and sending share."""

    posts: Posts
    connections: Connections
    materials: Materials
    clock: Clock

    async def connection(self, company_key: str) -> Connection:
        """The working connection of the company."""
        found = await self.connections.read(company_key)
        if found is None:
            raise LinkedInProblemError(Problem.NOT_CONNECTED)
        if not found.works(self.clock.now()):
            raise LinkedInProblemError(Problem.CONNECTION_ENDED)
        return found


@dataclass(frozen=True)
class AskForPost:
    """A person presses publish, sets a time or takes it back."""

    desk: PostDesk

    async def ask(self, ask: Ask, shown: str) -> None:
        """Set the post for its time, or say why not."""
        connection = await self.desk.connection(ask.company_key)
        await self.desk.materials.check(ask.key, shown)
        at = checked_time(ask, connection, self.desk.clock.now())
        if not await self.desk.posts.ask(ask, at):
            raise LinkedInProblemError(refusal_of(await self.desk.posts.read(ask.key)))

    async def cancel(self, key: PostKey) -> None:
        """Take back a post that did not start."""
        if not await self.desk.posts.cancel(key):
            raise LinkedInProblemError(Problem.NOT_SCHEDULED)


@dataclass(frozen=True)
class SendPost:
    """Sends one due post."""

    desk: PostDesk
    channel: Channel
    notices: Notices

    async def run(self, key: PostKey) -> None:
        """Send it, unless it is not due or someone else sends it."""
        claimed = await self.desk.posts.claim(key)
        await self.desk.posts.commit()
        if claimed is None:
            return
        try:
            urn = await self._send(claimed)
        except (AnswerLostError, LinkedInProblemError) as error:
            await self._not_posted(claimed, error)
        else:
            await self.desk.posts.published(claimed, urn)
        await self.desk.posts.commit()

    async def _not_posted(
        self, claimed: Claimed, error: AnswerLostError | LinkedInProblemError
    ) -> None:
        if isinstance(error, AnswerLostError):
            await self.desk.posts.lost(claimed)
        else:
            await self.desk.posts.failed(claimed, error.problem)
        await self.notices.not_posted(claimed)

    async def _send(self, claimed: Claimed) -> str:
        """The address of the post."""
        connection = await self.desk.connection(claimed.company_key)
        material = await self.desk.materials.load(claimed.key)
        await self.desk.posts.commit()
        try:
            document = await self.channel.upload(connection, material)
            await self._mark(claimed)
            return await self.channel.post(connection, material, document)
        except LinkedInProblemError as error:
            if error.problem is Problem.CONNECTION_ENDED:
                await self.desk.connections.ended(connection)
            raise

    async def _mark(self, claimed: Claimed) -> None:
        """Say that LinkedIn is told now, while the post is still this sender's."""
        is_mine = await self.desk.posts.posting(claimed)
        await self.desk.posts.commit()
        if not is_mine:
            raise LinkedInProblemError(Problem.INTERRUPTED)


@dataclass(frozen=True)
class DuePosts:
    """What the worker looks at again and again."""

    posts: Posts
    notices: Notices

    async def close_stale(self) -> int:
        """Close what a sender that went away left open, and tell who asked."""
        stale = await self.posts.close_stale()
        for claimed in stale:
            await self.notices.not_posted(claimed)
        await self.posts.commit()
        return len(stale)

    async def due(self) -> Sequence[PostKey]:
        """The posts whose time has come."""
        return await self.posts.due()


__all__ = ["AskForPost", "DuePosts", "PostDesk", "SendPost"]
