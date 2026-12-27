"""LinkedIn's sign-in over HTTP."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import timedelta
from urllib.parse import quote, urlencode

import httpx

from rag_backend.modules.linkedin.constants import (
    AUTHORIZE_URL,
    GRANT_URL,
    MEMBER_URL,
    SCOPES,
    Problem,
)
from rag_backend.modules.linkedin.domain.models import (
    Grant,
    LinkedInProblemError,
    Member,
)
from rag_backend.modules.linkedin.domain.ports import Clock
from rag_backend.modules.linkedin.infrastructure.answers import (
    MemberAnswer,
    TokenAnswer,
    answer,
)

_SCOPE_BREAK = re.compile(r"[\s,]+")


@dataclass(frozen=True)
class LinkedInApp:
    """The app registered at LinkedIn."""

    client_id: str
    client_secret: str = field(repr=False)
    return_address: str


@dataclass(frozen=True)
class HttpSignIn:
    """Asks LinkedIn. Neither the code nor the token is logged."""

    app: LinkedInApp
    client: httpx.AsyncClient
    clock: Clock

    def address(self, state: str) -> str:
        """Where a person agrees to the connection."""
        query = urlencode(
            {
                "response_type": "code",
                "client_id": self.app.client_id,
                "redirect_uri": self.app.return_address,
                "state": state,
                "scope": " ".join(SCOPES),
            },
            quote_via=quote,
        )
        return f"{AUTHORIZE_URL}?{query}"

    async def grant(self, code: str) -> Grant:
        """Trade the code of a person who agreed."""
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": self.app.client_id,
            "client_secret": self.app.client_secret,
            "redirect_uri": self.app.return_address,
        }
        try:
            response = await self.client.post(GRANT_URL, data=form)
        except httpx.HTTPError:
            raise LinkedInProblemError(Problem.UNREACHABLE) from None
        if response.is_client_error:
            raise LinkedInProblemError(Problem.REFUSED)
        found = answer(response, TokenAnswer)
        return Grant(
            token=found.access_token.get_secret_value(),
            ends_at=self.clock.now() + timedelta(seconds=found.expires_in),
            scopes=frozenset(_SCOPE_BREAK.split(found.scope)),
        )

    async def member(self, grant: Grant) -> Member:
        """Whose profile it is."""
        headers = {"Authorization": f"Bearer {grant.token}"}
        try:
            response = await self.client.get(MEMBER_URL, headers=headers)
        except httpx.HTTPError:
            raise LinkedInProblemError(Problem.UNREACHABLE) from None
        found = answer(response, MemberAnswer)
        return Member(found.sub, found.name)


__all__ = ["HttpSignIn", "LinkedInApp"]
