"""JWT authentication utilities."""

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from rag_backend.domain.constants import (
    ENCODING_UTF8,
    JWT_ALGORITHM,
    JWT_CLAIM_COMPANY,
    JWT_CLAIM_ISSUED_AT,
    JWT_CLAIM_SIGNED_IN_AT,
    JWT_CLAIM_TOKEN_VERSION,
    JWT_TYPE_ANON,
    JWT_TYPE_AUTH,
)
from rag_backend.domain.constants.auth import SIGN_IN_MAX_HOURS
from rag_backend.domain.models import User
from rag_backend.infrastructure.config.settings import Settings


def create_access_token(
    settings: Settings,
    user: User,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a JWT access token for an authenticated user.

    The token carries the user's token version (claim ``tv``), so a password
    change, which bumps the version, invalidates every token issued before it.
    The token of a company's user also names the company (claim ``company``).

    Args:
        settings: Application settings containing the secret key.
        user: The user to create the token for.
        expires_delta: Optional custom expiration time.

    Returns:
        Encoded JWT token string.
    """
    now = datetime.now(UTC)
    expire = now + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    return _signed(settings, {**_claims(user, now), "exp": expire})


def _claims(user: User, signed_in_at: datetime) -> dict[str, object]:
    """What a token says about its user and their sign-in, without its end."""
    claims: dict[str, object] = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value,
        "type": JWT_TYPE_AUTH,
        JWT_CLAIM_TOKEN_VERSION: user.token_version,
        JWT_CLAIM_ISSUED_AT: datetime.now(UTC),
        JWT_CLAIM_SIGNED_IN_AT: int(signed_in_at.timestamp()),
    }
    if user.company_key is not None:
        claims[JWT_CLAIM_COMPANY] = user.company_key
    return claims


def _signed(settings: Settings, payload: dict[str, object]) -> str:
    return jwt.encode(
        payload, settings.secret_key.get_secret_value(), algorithm=JWT_ALGORITHM
    )


def _signed_in_at(payload: Mapping[str, object]) -> datetime | None:
    """When the password was entered; for a token from before renewals, its start."""
    value = payload.get(JWT_CLAIM_SIGNED_IN_AT, payload.get(JWT_CLAIM_ISSUED_AT))
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return datetime.fromtimestamp(value, UTC)


def renew_access_token(
    settings: Settings, user: User, payload: Mapping[str, object]
) -> str | None:
    """A fresh token for the sign-in of a valid ``payload``.

    It lasts as long as a new one, but never past ``SIGN_IN_MAX_HOURS`` from the
    password. None when that moment has passed or the token does not say when it began.
    """
    signed_in_at = _signed_in_at(payload)
    if signed_in_at is None:
        return None
    now = datetime.now(UTC)
    last = signed_in_at + timedelta(hours=SIGN_IN_MAX_HOURS)
    if last <= now:
        return None
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    return _signed(settings, {**_claims(user, signed_in_at), "exp": min(expire, last)})


def create_anonymous_token(
    settings: Settings,
    conversation_id: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a JWT access token for an anonymous visitor.

    Args:
        settings: Application settings containing the secret key.
        conversation_id: The conversation ID for the anonymous session.
        expires_delta: Optional custom expiration time.

    Returns:
        Encoded JWT token string.
    """
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.anon_token_expire_minutes)
    )
    payload = {
        "sub": f"anon:{conversation_id}",
        "conversation_id": conversation_id,
        "type": JWT_TYPE_ANON,
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(
        payload, settings.anon_secret_key.get_secret_value(), algorithm=JWT_ALGORITHM
    )


def decode_access_token(settings: Settings, token: str) -> dict[str, object] | None:
    """Decode and validate an authenticated JWT access token.

    Args:
        settings: Application settings containing the secret key.
        token: The JWT token string to decode.

    Returns:
        Token payload dict if valid, None otherwise.
    """
    try:
        payload = jwt.decode(
            token, settings.secret_key.get_secret_value(), algorithms=[JWT_ALGORITHM]
        )
        if payload.get("type") != JWT_TYPE_AUTH:
            return None
        return payload
    except jwt.PyJWTError:
        return None


def decode_anonymous_token(settings: Settings, token: str) -> dict[str, object] | None:
    """Decode and validate an anonymous JWT token.

    Args:
        settings: Application settings containing the anonymous secret key.
        token: The JWT token string to decode.

    Returns:
        Token payload dict if valid, None otherwise.
    """
    try:
        payload = jwt.decode(
            token,
            settings.anon_secret_key.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
        )
        if payload.get("type") != JWT_TYPE_ANON:
            return None
        return payload
    except jwt.PyJWTError:
        return None


def hash_password(password: str) -> str:
    """Hash a password using bcrypt.

    Args:
        password: Plain text password.

    Returns:
        Hashed password string.
    """
    password_bytes = password.encode(ENCODING_UTF8)[:72]
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode(ENCODING_UTF8)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hash.

    Args:
        plain_password: Plain text password to verify.
        hashed_password: Hashed password to check against.

    Returns:
        True if the password matches, False otherwise.
    """
    plain_bytes = plain_password.encode(ENCODING_UTF8)[:72]
    hash_bytes = hashed_password.encode(ENCODING_UTF8)
    return bcrypt.checkpw(plain_bytes, hash_bytes)
