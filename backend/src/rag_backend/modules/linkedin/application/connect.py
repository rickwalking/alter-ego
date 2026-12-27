"""Connect the LinkedIn profile of a person to a company."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.modules.linkedin.constants import SCOPE_POST, Problem
from rag_backend.modules.linkedin.domain.models import (
    Connection,
    LinkedInProblemError,
    Visitor,
)
from rag_backend.modules.linkedin.domain.ports import Connections, SignIn, Visits


@dataclass(frozen=True)
class ConnectProfile:
    """One person at a time goes to LinkedIn and comes back."""

    sign_in: SignIn
    visits: Visits
    connections: Connections

    async def start(self, visitor: Visitor) -> str:
        """Where the person goes."""
        return self.sign_in.address(await self.visits.start(visitor))

    async def came_back(self, visitor: Visitor, state: str) -> None:
        """Refuse a return that is not theirs, is too old or was used."""
        if not await self.visits.finish(state, visitor):
            raise LinkedInProblemError(Problem.STATE_INVALID)

    async def finish(self, visitor: Visitor, code: str) -> Connection:
        """Keep the connection of a person who came back."""
        grant = await self.sign_in.grant(code)
        if SCOPE_POST not in grant.scopes:
            raise LinkedInProblemError(Problem.PERMISSION_MISSING)
        connection = Connection(
            company_key=visitor.company_key,
            member=await self.sign_in.member(grant),
            ends_at=grant.ends_at,
            token=grant.token,
        )
        await self.connections.keep(connection, visitor.user_id)
        return connection


__all__ = ["ConnectProfile"]
