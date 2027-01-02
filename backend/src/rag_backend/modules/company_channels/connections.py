"""Check, connect, replace and remove the Instagram account of a company."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import User
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import (
    chosen_profile,
    ensure_company_may_publish,
)
from rag_backend.modules.company_channels.constants import (
    CHANNEL_INSTAGRAM,
    ERR_ACCOUNT_CHANGED,
    ERR_ACCOUNT_OF_OWNER,
    TOKEN_LIFETIME,
)
from rag_backend.modules.company_channels.domain.errors import (
    AccountRefusedError,
    NotConnectedError,
)
from rag_backend.modules.company_channels.infrastructure.channel_rows import (
    channel_of,
    remove_channel,
)
from rag_backend.modules.company_channels.infrastructure.instagram_account import (
    InstagramAccount,
    InstagramAccounts,
)
from rag_backend.modules.company_channels.infrastructure.publication_rows import (
    end_waiting,
    leave_out_approved,
)
from rag_backend.modules.company_channels.infrastructure.vault import Slot, vault_of


@dataclass(frozen=True)
class SentToken:
    """A token a person sends, and the account the page showed for it."""

    token: SecretStr
    account_id: str


@dataclass(frozen=True)
class CompanyInstagram:
    """The Instagram of the company at work; ``company`` comes from the server."""

    session: AsyncSession
    settings: Settings
    company: str

    @property
    def slot(self) -> Slot:
        """Where the company's connection lies."""
        return Slot(self.company, CHANNEL_INSTAGRAM)

    async def check(self, token: SecretStr) -> InstagramAccount:
        """Which account the token is for; nothing is stored."""
        vault_of(self.settings)
        account = await InstagramAccounts().read(token)
        if account.account_id == self.settings.meta_ig_user_id.strip():
            raise AccountRefusedError(ERR_ACCOUNT_OF_OWNER)
        return account

    async def connect(self, person: User, sent: SentToken) -> None:
        """Store the token of the account the person saw, over the one before.

        Automatic publishing stays on only for the same account; the caller commits.
        """
        from rag_backend.infrastructure.database.models import CompanyChannelModel

        account = await self.check(sent.token)
        if account.account_id != sent.account_id:
            raise AccountRefusedError(ERR_ACCOUNT_CHANGED)
        now, before = datetime.now(UTC), await channel_of(self.session, self.slot)
        keeps = before is not None and before.account_id == account.account_id
        await self.session.merge(
            CompanyChannelModel(
                company_key=self.company,
                channel=CHANNEL_INSTAGRAM,
                sealed_token=vault_of(self.settings).seal(
                    self.slot, sent.token.get_secret_value().strip()
                ),
                account_id=account.account_id,
                account_name=account.name,
                connected_by=str(person.id),
                connected_by_name=person.full_name,
                connected_at=now,
                expires_at=now + TOKEN_LIFETIME,
                renewed_at=None,
                renewal_tried_at=None,
                renewal_problem=None,
                problem=None,
                automatic=before is not None and keeps and before.automatic,
            )
        )
        await self.session.flush()

    async def disconnect(self) -> None:
        """Delete the token and end what waits for it; the caller commits."""
        if not await remove_channel(self.session, self.slot):
            raise NotConnectedError
        await end_waiting(self.session, self.slot)

    async def publish_by_itself(self, *, on: bool) -> None:
        """Turn automatic publishing on or off; the caller commits.

        What is approved already stays where it is, and only later approvals go out.
        """
        row = await channel_of(self.session, self.slot)
        if row is None:
            raise NotConnectedError
        if on:
            ensure_company_may_publish(chosen_profile())
            await leave_out_approved(self.session, self.slot)
        row.automatic = on
        await self.session.flush()


__all__ = ["CompanyInstagram", "SentToken"]
