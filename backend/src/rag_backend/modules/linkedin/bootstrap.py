"""Composition root of the LinkedIn module."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot import FernetTokenCipher, encryption_key_usable
from rag_backend.modules.linkedin.application.connect import ConnectProfile
from rag_backend.modules.linkedin.application.publish import (
    AskForPost,
    DuePosts,
    PostDesk,
    SendPost,
)
from rag_backend.modules.linkedin.constants import RETURN_PATH
from rag_backend.modules.linkedin.infrastructure.channel import HttpChannel
from rag_backend.modules.linkedin.infrastructure.connection_rows import (
    SqlConnections,
    SqlVisits,
)
from rag_backend.modules.linkedin.infrastructure.materials import SqlMaterials
from rag_backend.modules.linkedin.infrastructure.notices import SqlNotices
from rag_backend.modules.linkedin.infrastructure.post_rows import SqlPosts
from rag_backend.modules.linkedin.infrastructure.rows import UtcClock
from rag_backend.modules.linkedin.infrastructure.sender import (
    LinkedInTick,
    SenderTasks,
    linkedin_client,
)
from rag_backend.modules.linkedin.infrastructure.sign_in import (
    HttpSignIn,
    LinkedInApp,
)


@dataclass(frozen=True)
class LinkedInSetup:
    """LinkedIn as this deployment may use it."""

    app: LinkedInApp
    encryption_key: str = field(repr=False)

    def desk(self, session: AsyncSession) -> PostDesk:
        """Everything about posts, on the caller's session."""
        clock = UtcClock()
        return PostDesk(
            posts=SqlPosts(session, clock),
            connections=self.connections(session),
            materials=SqlMaterials(session),
            clock=clock,
        )

    def connections(self, session: AsyncSession) -> SqlConnections:
        """The kept connections."""
        cipher = FernetTokenCipher(self.encryption_key)
        return SqlConnections(session, cipher, UtcClock())

    def asks(self, session: AsyncSession) -> AskForPost:
        """What a person does with a post."""
        return AskForPost(self.desk(session))

    def connect(
        self, session: AsyncSession, client: httpx.AsyncClient
    ) -> ConnectProfile:
        """How a person connects a profile."""
        clock = UtcClock()
        return ConnectProfile(
            sign_in=HttpSignIn(self.app, client, clock),
            visits=SqlVisits(session, clock),
            connections=self.connections(session),
        )

    def sender(self, session: AsyncSession, client: httpx.AsyncClient) -> SendPost:
        """Sends one post."""
        return SendPost(self.desk(session), HttpChannel(client), SqlNotices(session))

    @asynccontextmanager
    async def open_sender(self) -> AsyncIterator[SendPost]:
        """A sender with a session and a client of its own."""
        async with get_session_maker()() as session, linkedin_client() as client:
            yield self.sender(session, client)

    def tasks(self) -> SenderTasks:
        """The senders that run beside the requests."""
        return SenderTasks(self.open_sender)


def due_posts(session: AsyncSession) -> DuePosts:
    """The posts the worker looks at."""
    return DuePosts(SqlPosts(session, UtcClock()), SqlNotices(session))


def linkedin_setup(settings: Settings) -> LinkedInSetup | None:
    """None until the app, the key for tokens and the public address are set."""
    secret = settings.linkedin_client_secret.get_secret_value().strip()
    client_id = settings.linkedin_client_id.strip()
    base = settings.carousel_public_base_url.rstrip("/")
    key = settings.credentials_encryption_key.get_secret_value()
    if not (secret and client_id and base and encryption_key_usable(key)):
        return None
    app = LinkedInApp(client_id, secret, f"{base}{RETURN_PATH}")
    return LinkedInSetup(app, key)


def linkedin_tick(settings: Settings) -> LinkedInTick | None:
    """The step of the worker, or None where LinkedIn is not set up."""
    setup = linkedin_setup(settings)
    if setup is None:
        return None
    return LinkedInTick(setup.tasks(), due_posts)


__all__ = ["LinkedInSetup", "linkedin_setup", "linkedin_tick"]
