"""The Instagram of one company for one post: its own account and token only."""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.domain.constants.instagram_publish import GRAPH_HOST_INSTAGRAM
from rag_backend.infrastructure.external.meta_instagram_publisher import (
    MetaInstagramPublisher,
    MetaInstagramPublisherConfig,
)
from rag_backend.modules.autopilot.channel_tools import SteppedInstagramGateway
from rag_backend.modules.company_channels.infrastructure.channel_rows import channel_of
from rag_backend.modules.company_channels.infrastructure.vault import Slot, Vault


@dataclass(frozen=True)
class CompanyTokenProvider:
    """Reads the company's token before every call to Instagram.

    When the company has none, or connected another account meanwhile, the answer is an
    empty text, which the publisher refuses before it sends anything. There is no other
    place a token could come from.
    """

    sessions: async_sessionmaker[AsyncSession]
    vault: Vault
    slot: Slot
    account_id: str

    async def get(self) -> str:
        """The token of the company for the account the post is for."""
        async with self.sessions() as session:
            row = await channel_of(session, self.slot)
        if row is None or row.account_id != self.account_id:
            return ""
        return self.vault.open(self.slot, row.sealed_token) or ""


def company_gateway(
    provider: CompanyTokenProvider, client: httpx.AsyncClient
) -> SteppedInstagramGateway:
    """The steps of one post on the company's account."""
    config = MetaInstagramPublisherConfig(
        ig_user_id=provider.account_id,
        graph_base=GRAPH_HOST_INSTAGRAM,
        token_provider=provider,
    )
    return SteppedInstagramGateway(MetaInstagramPublisher(config, client))


__all__ = ["CompanyTokenProvider", "company_gateway"]
