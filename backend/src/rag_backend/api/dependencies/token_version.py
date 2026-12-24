"""Refuse an access token issued before the user's last password change.

A password change bumps ``users.token_version``; every access token carries the
version it was issued with (claim ``tv``). The dependencies that load the user
for a request compare the two with :func:`reject_stale_token`, so a stale token
costs no extra database read and answers 401 exactly like an expired one.

A token without ``tv`` was issued before versions existed and counts as version
0, so the tokens alive at deploy time keep working until the user's first
change. A ``tv`` that is not a whole number is treated as stale.

The token of a company's user also names the company. It must be the stored one, so a
token without it never opens the installation's own studio to that user. Past the
account's own routes, the company gate must also have bound the request to it.
"""

from collections.abc import Mapping
from typing import NoReturn, Protocol

from fastapi import HTTPException, status

from rag_backend.api.constants import (
    ERR_INVALID_OR_EXPIRED_TOKEN,
    WWW_AUTHENTICATE_BEARER,
)
from rag_backend.domain.constants import (
    JWT_CLAIM_COMPANY,
    JWT_CLAIM_TOKEN_VERSION,
    TOKEN_VERSION_BEFORE_VERSIONING,
)
from rag_backend.modules.business_profile import works_as_member


def claimed_token_version(payload: Mapping[str, object]) -> int | None:
    """The version a token was issued with: 0 without ``tv``, None if malformed."""
    value = payload.get(JWT_CLAIM_TOKEN_VERSION, TOKEN_VERSION_BEFORE_VERSIONING)
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


class SessionUser(Protocol):
    """What a token says about its user, as stored now."""

    @property
    def token_version(self) -> int:
        """Bumped by each password change."""

    @property
    def company_key(self) -> str | None:
        """The company the user works for."""


def is_current_token(payload: Mapping[str, object], user: SessionUser) -> bool:
    """Whether the token has the user's current version and company."""
    return (
        claimed_token_version(payload) == user.token_version
        and payload.get(JWT_CLAIM_COMPANY) == user.company_key
    )


def reject_stale_token(payload: Mapping[str, object], user: SessionUser) -> None:
    """Refuse (401, like an expired token) a token that is no longer the user's."""
    if not is_current_token(payload, user):
        _refuse()


def _refuse() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=ERR_INVALID_OR_EXPIRED_TOKEN,
        headers=WWW_AUTHENTICATE_BEARER,
    )


def is_outside_company(user: SessionUser) -> bool:
    """Whether a company's user got past the company gate without being bound."""
    return user.company_key is not None and not works_as_member()


def reject_outside_company(user: SessionUser) -> None:
    """Refuse (401) a company's user whose request the company gate did not bind."""
    if is_outside_company(user):
        _refuse()


__all__ = [
    "claimed_token_version",
    "is_current_token",
    "is_outside_company",
    "reject_outside_company",
    "reject_stale_token",
]
