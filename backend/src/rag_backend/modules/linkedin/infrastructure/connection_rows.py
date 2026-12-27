"""The connections with their encrypted token, and the people on their way."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.infrastructure.database.models.linkedin import (
    LinkedInConnectionModel,
    LinkedInVisitModel,
)
from rag_backend.modules.autopilot import CredentialDecryptError, FernetTokenCipher
from rag_backend.modules.linkedin.constants import NAME_MAX_CHARS, STATE_LIFETIME
from rag_backend.modules.linkedin.domain.models import Connection, Member, Visitor
from rag_backend.modules.linkedin.domain.ports import Clock
from rag_backend.modules.linkedin.infrastructure.rows import NewRow, aware

_STATE_BYTES = 32


@dataclass(frozen=True)
class SqlConnections:
    """Reads and writes ``linkedin_connections``; the caller commits."""

    session: AsyncSession
    cipher: FernetTokenCipher
    clock: Clock

    async def read(self, company_key: str) -> Connection | None:
        """The connection of this company alone.

        A token another key encrypted cannot be read: the person connects again.
        """
        row = await self.session.scalar(
            select(LinkedInConnectionModel)
            .where(LinkedInConnectionModel.company_key == company_key)
            .execution_options(populate_existing=True)
        )
        if row is None:
            return None
        try:
            token = self.cipher.decrypt(row.encrypted_token)
        except CredentialDecryptError:
            return None
        return Connection(
            company_key=company_key,
            member=Member(row.member_id, row.member_name),
            ends_at=aware(row.ends_at),
            token=token,
        )

    async def keep(self, connection: Connection, user_id: str) -> None:
        """Keep it in place of the one before."""
        values = {
            "member_id": connection.member.member_id,
            "member_name": connection.member.name[:NAME_MAX_CHARS],
            "encrypted_token": self.cipher.encrypt(connection.token),
            "ends_at": connection.ends_at,
            "connected_by": user_id,
            "connected_at": self.clock.now(),
        }
        key = {"company_key": connection.company_key}
        await NewRow(LinkedInConnectionModel, key, values).put(self.session)

    async def forget(self, company_key: str) -> None:
        """Remove it with its token."""
        await self.session.execute(
            delete(LinkedInConnectionModel).where(
                LinkedInConnectionModel.company_key == company_key
            )
        )

    async def ended(self, connection: Connection) -> None:
        """LinkedIn no longer takes this token. A newer connection stays."""
        await self.session.execute(
            update(LinkedInConnectionModel)
            .where(LinkedInConnectionModel.company_key == connection.company_key)
            .where(LinkedInConnectionModel.ends_at == connection.ends_at)
            .values(ends_at=self.clock.now())
        )


def _hash(state: str) -> str:
    return hashlib.sha256(state.encode()).hexdigest()


@dataclass(frozen=True)
class SqlVisits:
    """Reads and writes ``linkedin_visits``; the caller commits."""

    session: AsyncSession
    clock: Clock

    async def start(self, visitor: Visitor) -> str:
        """A secret that comes back with this person. Old visits go."""
        now = self.clock.now()
        await self.session.execute(
            delete(LinkedInVisitModel).where(
                LinkedInVisitModel.started_at < now - STATE_LIFETIME
            )
        )
        state = secrets.token_urlsafe(_STATE_BYTES)
        self.session.add(
            LinkedInVisitModel(
                state_hash=_hash(state),
                user_id=visitor.user_id,
                company_key=visitor.company_key,
                started_at=now,
            )
        )
        await self.session.flush()
        return state

    async def finish(self, state: str, visitor: Visitor) -> bool:
        """Whether it is theirs and still counts. It works once."""
        found = await self.session.execute(
            delete(LinkedInVisitModel)
            .where(
                LinkedInVisitModel.state_hash == _hash(state),
                LinkedInVisitModel.user_id == visitor.user_id,
                LinkedInVisitModel.company_key == visitor.company_key,
                LinkedInVisitModel.started_at >= self.clock.now() - STATE_LIFETIME,
            )
            .returning(LinkedInVisitModel.state_hash)
        )
        return found.first() is not None


__all__ = ["SqlConnections", "SqlVisits"]
