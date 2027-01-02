"""Renew the tokens of the companies before they end."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Protocol

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.logging import get_logger
from rag_backend.modules.autopilot.channel_tools import (
    HttpxInstagramTokenClient,
    RefreshGrant,
    RefreshRequest,
    TokenRefreshError,
)
from rag_backend.modules.company_channels.constants import (
    ERR_ACCESS_ENDED,
    ERR_SILENT,
    LOG_RENEWAL_FAILED,
)
from rag_backend.modules.company_channels.domain.answers import (
    TOKEN_PROBLEMS,
    meaning_of,
)
from rag_backend.modules.company_channels.domain.renewal import TokenAge, is_due
from rag_backend.modules.company_channels.infrastructure.channel_rows import (
    all_slots,
    aware,
    aware_or_none,
    change_while_sealed,
    channel_of,
)
from rag_backend.modules.company_channels.infrastructure.vault import (
    Slot,
    Vault,
    vault_of,
)

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models import CompanyChannelModel

logger = get_logger()
_SERVER_ERROR = 500


class RenewalClient(Protocol):
    """Exchanges a token for a younger one."""

    async def refresh(self, request: RefreshRequest) -> RefreshGrant:
        """Raises ``TokenRefreshError`` when Instagram does not give one."""
        ...


@dataclass(frozen=True)
class CompanyRenewals:
    """The worker's step that keeps the connections working."""

    sessions: async_sessionmaker[AsyncSession]
    settings: Settings
    client: RenewalClient

    @classmethod
    def over_http(
        cls, sessions: async_sessionmaker[AsyncSession], settings: Settings
    ) -> CompanyRenewals:
        """With the renewal call of the site's own token."""
        return cls(sessions, settings, HttpxInstagramTokenClient())

    async def run(self) -> None:
        """Renew what is due; one failure never stops another."""
        vault = vault_of(self.settings)
        async with self.sessions() as session:
            slots = await all_slots(session)
        for slot in slots:
            try:
                await self._renew(vault, slot)
            except Exception as exc:
                logger.warning(
                    LOG_RENEWAL_FAILED,
                    company=slot.company,
                    error_type=type(exc).__name__,
                )

    async def _renew(self, vault: Vault, slot: Slot) -> None:
        now = datetime.now(UTC)
        row = await self._taken(slot, now)
        if row is None:
            return
        token = vault.open(slot, row.sealed_token)
        if token is None:
            await self._write(row, {"problem": ERR_ACCESS_ENDED})
            return
        try:
            grant = await self.client.refresh(RefreshRequest(token=token))
        except TokenRefreshError as exc:
            await self._note(row, exc)
            return
        await self._write(
            row,
            {
                "sealed_token": vault.seal(slot, grant.access_token),
                "expires_at": now + timedelta(seconds=grant.expires_in),
                "renewed_at": now,
                "renewal_problem": None,
            },
        )

    async def _taken(self, slot: Slot, now: datetime) -> CompanyChannelModel | None:
        """The connection, when it is due; the try counts for today however it ends."""
        async with self.sessions() as session:
            row = await channel_of(session, slot)
            if row is None or not is_due(_age(row), now):
                return None
            took = await change_while_sealed(session, row, {"renewal_tried_at": now})
            await session.commit()
            return row if took else None

    async def _note(self, row: CompanyChannelModel, exc: TokenRefreshError) -> None:
        """Tell the company: connect again, or that the next try is tomorrow."""
        silent = exc.status_code == 0 or exc.status_code >= _SERVER_ERROR
        code = ERR_SILENT if silent else meaning_of(str(exc.error_code))
        logger.warning(LOG_RENEWAL_FAILED, company=row.company_key, code=code)
        field = "problem" if code in TOKEN_PROBLEMS else "renewal_problem"
        await self._write(row, {field: code})

    async def _write(self, row: CompanyChannelModel, values: dict[str, object]) -> None:
        """Nothing is written over a token the company connected meanwhile."""
        async with self.sessions() as session:
            await change_while_sealed(session, row, values)
            await session.commit()


def _age(row: CompanyChannelModel) -> TokenAge:
    return TokenAge(
        connected_at=aware(row.connected_at),
        expires_at=aware(row.expires_at),
        renewed_at=aware_or_none(row.renewed_at),
        tried_at=aware_or_none(row.renewal_tried_at),
    )


__all__ = ["CompanyRenewals", "RenewalClient"]
