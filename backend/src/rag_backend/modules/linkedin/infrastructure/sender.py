"""Runs the sender beside the requests of the web process.

A press starts it at once. The worker tick starts the scheduled posts, and those whose
process went away before they were claimed.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass

import httpx
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.linkedin.application.publish import DuePosts, SendPost
from rag_backend.modules.linkedin.constants import LOG_CRASHED
from rag_backend.modules.linkedin.domain.models import PostKey

logger = structlog.get_logger(__name__)

_CONNECT_SECONDS = 10.0
_ANSWER_SECONDS = 120.0

_running: set[asyncio.Task[None]] = set()

OpenSender = Callable[[], AbstractAsyncContextManager[SendPost]]


@asynccontextmanager
async def linkedin_client() -> AsyncIterator[httpx.AsyncClient]:
    """A client that follows no redirect, so the token goes nowhere else."""
    timeout = httpx.Timeout(_ANSWER_SECONDS, connect=_CONNECT_SECONDS)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        yield client


@dataclass(frozen=True)
class SenderTasks:
    """Starts one task for each post."""

    open_sender: OpenSender

    def start(self, key: PostKey) -> None:
        """Send this post now, unless someone else does."""
        task = asyncio.create_task(self._run(key))
        _running.add(task)
        task.add_done_callback(_running.discard)

    async def _run(self, key: PostKey) -> None:
        """A sender that breaks leaves the post open; the tick closes it later."""
        try:
            async with self.open_sender() as sender:
                await sender.run(key)
        except Exception:
            logger.exception(LOG_CRASHED, project_id=key.project_id)


async def running_senders() -> None:
    """Wait for the posts under way."""
    await asyncio.gather(*_running)


@dataclass(frozen=True)
class LinkedInTick:
    """The step of the worker: closes what was left open and starts what is due."""

    tasks: SenderTasks
    posts_on: Callable[[AsyncSession], DuePosts]

    async def tick(self, db: AsyncSession) -> int:
        """How many posts were touched."""
        posts = self.posts_on(db)
        closed = await posts.close_stale()
        due = await posts.due()
        for key in due:
            self.tasks.start(key)
        return closed + len(due)


__all__ = ["LinkedInTick", "SenderTasks", "linkedin_client", "running_senders"]
