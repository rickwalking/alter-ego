"""Ask Instagram which account a token is for and whether it may publish there."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

import httpx
from pydantic import SecretStr

from rag_backend.domain.constants import COOKIE_ACCESS_TOKEN
from rag_backend.domain.constants.instagram_publish import (
    FIELD_FIELDS,
    GRAPH_HOST_INSTAGRAM,
    GRAPH_REQUEST_DEADLINE_SECONDS,
)
from rag_backend.infrastructure.external.instagram_graph_error import (
    InstagramGraphError,
)
from rag_backend.infrastructure.external.instagram_graph_payloads import (
    error_from,
    json_dict,
)
from rag_backend.infrastructure.external.instagram_token import (
    StaticInstagramTokenProvider,
)
from rag_backend.infrastructure.external.meta_instagram_publisher import (
    MetaInstagramPublisher,
    MetaInstagramPublisherConfig,
)
from rag_backend.modules.company_channels.constants import (
    ERR_KIND_UNKNOWN,
    ERR_PERSONAL_ACCOUNT,
    ERR_REFUSED,
    STARTS_WITH,
    TOKEN_LONGEST,
    TOKEN_SHORTEST,
)
from rag_backend.modules.company_channels.domain.answers import meaning_of
from rag_backend.modules.company_channels.domain.errors import (
    AccountRefusedError,
    ChannelSilentError,
)
from rag_backend.modules.company_channels.infrastructure.http import instagram_client

_PATH_ME = "/me"
_FIELD_USER = "user_id"
_FIELD_NAME = "username"
_FIELD_KIND = "account_type"
_ASKED = ",".join((_FIELD_USER, _FIELD_NAME, _FIELD_KIND))
_PERSONAL = "PERSONAL"


@dataclass(frozen=True)
class InstagramAccount:
    """The account behind a token."""

    account_id: str
    name: str


class InstagramAccounts:
    """Reads from Instagram; nothing is posted and nothing is stored."""

    def __init__(self, graph_base: str = GRAPH_HOST_INSTAGRAM) -> None:
        self._base = graph_base

    async def read(self, token: SecretStr) -> InstagramAccount:
        """The account, when the token may publish on it.

        Raises ``AccountRefusedError`` with the reason, or ``ChannelSilentError``.
        """
        secret = _plausible(token)
        async with instagram_client() as client:
            try:
                account = _account(await self._me(client, secret))
                await self._ensure_may_publish(client, (account.account_id, secret))
            except InstagramGraphError as exc:
                if exc.transient:
                    raise ChannelSilentError from None
                raise AccountRefusedError(meaning_of(exc.error_code)) from None
            except (httpx.HTTPError, TimeoutError, ValueError):
                raise ChannelSilentError from None
        return account

    async def _me(self, client: httpx.AsyncClient, token: str) -> dict[str, object]:
        query = {FIELD_FIELDS: _ASKED, COOKIE_ACCESS_TOKEN: token}
        async with asyncio.timeout(GRAPH_REQUEST_DEADLINE_SECONDS):
            answer = await client.get(f"{self._base}{_PATH_ME}", params=query)
        if not answer.is_success:
            raise error_from(answer)
        return json_dict(answer)

    async def _ensure_may_publish(
        self, client: httpx.AsyncClient, who: tuple[str, str]
    ) -> None:
        """Its publishing limit can be read only with the permission to publish."""
        account_id, token = who
        config = MetaInstagramPublisherConfig(
            ig_user_id=account_id,
            graph_base=self._base,
            token_provider=StaticInstagramTokenProvider(token),
        )
        publisher = MetaInstagramPublisher(config, client)
        await publisher.content_publishing_remaining()


def _plausible(token: SecretStr) -> str:
    """The token without the spaces around it, unless it cannot be one of Instagram."""
    secret = token.get_secret_value().strip()
    fits = TOKEN_SHORTEST <= len(secret) <= TOKEN_LONGEST and secret.isascii()
    if not fits or not secret.startswith(STARTS_WITH) or len(secret.split()) != 1:
        raise AccountRefusedError(ERR_KIND_UNKNOWN)
    return secret


def _account(said: dict[str, object]) -> InstagramAccount:
    if str(said.get(_FIELD_KIND, "")).upper() == _PERSONAL:
        raise AccountRefusedError(ERR_PERSONAL_ACCOUNT)
    account_id, name = said.get(_FIELD_USER), said.get(_FIELD_NAME)
    if not account_id or not name:
        raise AccountRefusedError(ERR_REFUSED)
    return InstagramAccount(str(account_id), str(name))


__all__ = ["InstagramAccount", "InstagramAccounts"]
