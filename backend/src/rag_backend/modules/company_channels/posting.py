"""Post what is due, each on the account of its own company, and each once.

The container of a post is stored before the post is made. An attempt after a lost
answer or a stopped server first asks Instagram about that container: one that was
published is only looked up, and one that was not is finished. Another is opened only
when the stored one can no longer become a post, or shows texts that changed.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.domain.constants.instagram_publish import ERR_INSTAGRAM_API_NO_ID
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.autopilot.channel_tools import (
    CarouselMedia,
    InstagramCallError,
    SteppedInstagramGateway,
    StoredContainer,
    reusable_container,
)
from rag_backend.modules.business_profile import CompanyChoiceError, company_chosen
from rag_backend.modules.company_channels.constants import (
    ATTEMPT_LIFETIME,
    ERR_ACCESS_ENDED,
    ERR_CHANNELS_OFF,
    ERR_COMPANY_CLOSED,
    ERR_DAILY_LIMIT,
    ERR_SILENT,
    LOG_POST_FAILED,
    PICTURES_LIFETIME,
    STATE_PUBLISHED,
)
from rag_backend.modules.company_channels.domain.answers import meaning_of
from rag_backend.modules.company_channels.domain.errors import (
    ChannelError,
    NotConnectedError,
    NotPublishableError,
)
from rag_backend.modules.company_channels.infrastructure.channel_rows import (
    aware,
    channel_of,
)
from rag_backend.modules.company_channels.infrastructure.company_token import (
    CompanyTokenProvider,
    company_gateway,
)
from rag_backend.modules.company_channels.infrastructure.http import instagram_client
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    Claim,
    claim_due,
    publication_of,
)
from rag_backend.modules.company_channels.infrastructure.vault import vault_of
from rag_backend.modules.company_channels.insured import WorkflowStates
from rag_backend.modules.company_channels.outcomes import Outcomes
from rag_backend.modules.company_channels.pictures import addresses, hash_of, new_key
from rag_backend.modules.company_channels.readiness import (
    Content,
    company_carousel,
    content_to_publish,
)
from rag_backend.modules.studio_companies import open_for_member

logger = get_logger()


class _TryAgainError(Exception):
    """The carousel changed while it was being prepared; the next attempt reads it."""


@dataclass(frozen=True)
class _Stored:
    """The container of an earlier attempt, and the content it was made of."""

    container: StoredContainer
    fingerprint: str | None


@dataclass(frozen=True)
class CompanyPosts:
    """The worker's step that posts for the companies."""

    sessions: async_sessionmaker[AsyncSession]
    settings: Settings
    states: WorkflowStates | None = None

    async def run_due(self) -> int:
        """Post everything that is due; one failure never stops another."""
        async with self.sessions() as session:
            claims = await claim_due(session, datetime.now(UTC))
            await session.commit()
        await asyncio.gather(*(self._run(claim) for claim in claims))
        return len(claims)

    async def _run(self, claim: Claim) -> None:
        """One post from its claim to its end, which is always written down."""
        ending = Outcomes(self.sessions, claim)
        try:
            async with asyncio.timeout(ATTEMPT_LIFETIME.total_seconds()):
                post_id = await self._as_company(claim)
        except ChannelError as exc:
            await ending.fail(exc.code)
        except CompanyChoiceError:
            await ending.fail(ERR_COMPANY_CLOSED)
        except InstagramCallError as exc:
            if exc.transient or exc.error_code == ERR_INSTAGRAM_API_NO_ID:
                await ending.later(ERR_SILENT)
            else:
                await ending.refused(exc.error_code, meaning_of(exc.error_code))
        except Exception as exc:
            logger.warning(
                LOG_POST_FAILED,
                project_id=claim.project_id,
                error_type=type(exc).__name__,
            )
            await ending.later(ERR_SILENT)
        else:
            await ending.published(post_id)
            await self._note_link(claim, post_id)

    async def _as_company(self, claim: Claim) -> str:
        opened = await open_for_member(claim.slot.company)
        with company_chosen(opened.key, opened.profile):
            return await self._post(claim)

    async def _post(self, claim: Claim) -> str:
        """The id of the one post of this carousel."""
        provider = await self._connection(claim)
        async with instagram_client() as client:
            gateway = company_gateway(provider, client)
            stored = await self._stored(claim, provider.account_id)
            if stored is not None and await gateway.was_published(stored.container):
                return await gateway.finish_container(stored.container)
            content = await self._content(claim)
            container = None
            if stored is not None and stored.fingerprint == content.fingerprint:
                now = datetime.now(UTC)
                container = await reusable_container(gateway, stored.container, now)
            if container is None:
                container = await self._open(claim, content, gateway)
            if await self._content(claim) != content:
                raise _TryAgainError
            return await gateway.finish_container(container)

    async def _connection(self, claim: Claim) -> CompanyTokenProvider:
        """The company's own connection, or the reason why it cannot be used."""
        vault = vault_of(self.settings)
        async with self.sessions() as session:
            row = await channel_of(session, claim.slot)
        if row is None:
            raise NotConnectedError
        if row.problem is not None:
            raise NotPublishableError(row.problem)
        if vault.open(claim.slot, row.sealed_token) is None:
            raise NotPublishableError(ERR_ACCESS_ENDED)
        return CompanyTokenProvider(self.sessions, vault, claim.slot, row.account_id)

    async def _content(self, claim: Claim) -> Content:
        async with self.sessions() as session:
            row = await company_carousel(session, claim.slot.company, claim.project_id)
            return await content_to_publish(session, row, self.states)

    async def _stored(self, claim: Claim, account_id: str) -> _Stored | None:
        """What an earlier attempt opened on the same account."""
        async with self.sessions() as session:
            row = await publication_of(session, claim.project_id, claim.slot.channel)
        if row is None or row.container_id is None or row.container_at is None:
            return None
        if row.account_id != account_id:
            return None
        container = StoredContainer(
            container_id=row.container_id, created_at=aware(row.container_at)
        )
        return _Stored(container, row.content_hash)

    async def _open(
        self, claim: Claim, content: Content, gateway: SteppedInstagramGateway
    ) -> StoredContainer:
        """Open the pictures, hand them to Instagram and store its container."""
        site = self.settings.carousel_public_base_url
        if not site:
            raise NotPublishableError(ERR_CHANNELS_OFF)
        if await gateway.quota_remaining() < 1:
            raise NotPublishableError(ERR_DAILY_LIMIT)
        begun, key = datetime.now(UTC), new_key()
        connection = await self._connection(claim)
        ending = Outcomes(self.sessions, claim)
        await ending.keep({
            "account_id": connection.account_id,
            "content_hash": content.fingerprint,
            "container_id": None,
            "container_at": None,
            "pictures_key": hash_of(key),
            "pictures_until": begun + PICTURES_LIFETIME,
        })
        pictures = addresses(site, key, content.slides)
        media = CarouselMedia(caption=content.caption, image_urls=pictures)
        container_id = await gateway.open_carousel(media)
        await ending.keep({"container_id": container_id, "container_at": begun})
        return StoredContainer(container_id=container_id, created_at=begun)

    async def _note_link(self, claim: Claim, post_id: str) -> None:
        """Store the address of the post; it is out with or without it."""
        try:
            provider = await self._connection(claim)
            async with instagram_client() as client:
                link = await company_gateway(provider, client).permalink(post_id)
        except (ChannelError, InstagramCallError, ValueError) as exc:
            logger.info(
                LOG_POST_FAILED,
                project_id=claim.project_id,
                error_type=type(exc).__name__,
            )
            return
        async with self.sessions() as session:
            row = await publication_of(session, claim.project_id, claim.slot.channel)
            if row is not None and row.state == STATE_PUBLISHED:
                row.permalink = link
                await session.commit()


__all__ = ["CompanyPosts"]
