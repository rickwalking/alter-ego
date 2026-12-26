"""Authentication and authorization FastAPI dependencies."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.requests import HTTPConnection
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import (
    ERR_ADMIN_REQUIRED,
    ERR_CODE_PASSWORD_CHANGE_REQUIRED,
    ERR_PASSWORD_CHANGE_REQUIRED,
    ERR_USER_NOT_FOUND,
)
from rag_backend.api.dependencies.token_version import (
    is_current_token,
    is_outside_company,
    reject_outside_company,
    reject_stale_token,
)
from rag_backend.api.middleware.auth import (
    get_current_user,
    get_current_user_optional,
    session_payload,
)
from rag_backend.api.middleware.coded_error_handler import CodedHTTPException
from rag_backend.domain.models import User
from rag_backend.infrastructure.database.config import get_session, get_session_maker
from rag_backend.infrastructure.database.user_repository import PostgresUserRepository


async def get_request_session(
    db: Annotated[AsyncSession, Depends(get_session)],
) -> AsyncSession:
    """Expose the per-request session to edge providers (e.g. the identity facade).

    ``Depends(get_session)`` is cached per request by FastAPI, so the session
    returned here is the SAME object :func:`get_user_repo` binds its repository
    to. The identity DI provider uses this to enlist that one session in the
    platform Unit of Work, keeping repository flushes and the UoW commit in a
    single transaction without importing ``infrastructure.database.config``.
    """
    return db


async def get_user_repo(
    db: Annotated[AsyncSession, Depends(get_session)],
) -> PostgresUserRepository:
    """Get user repository bound to the per-request session."""
    return PostgresUserRepository(db)


async def require_signed_in_user(
    payload: Annotated[dict[str, str], Depends(get_current_user)],
    repo: Annotated[PostgresUserRepository, Depends(get_user_repo)],
) -> User:
    """Require a signed-in, active user, even one who must change the password.

    Only ``/api/auth/me``, ``/renew`` and ``/change-password`` use this directly;
    every other protected endpoint goes through
    :func:`require_authenticated_user`, which also refuses a user who must
    change the password first. A token issued before the user's last password
    change is refused here, so it is refused everywhere.

    Args:
        payload: JWT payload from get_current_user.
        repo: User repository.

    Returns:
        Authenticated User entity.

    Raises:
        HTTPException: If user not found or inactive, or the token is stale.
    """
    user_id = UUID(payload["sub"])
    user = await repo.get_by_id(user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ERR_USER_NOT_FOUND,
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is deactivated",
        )

    reject_stale_token(payload, user)
    return user


@dataclass(frozen=True)
class SignedInSession:
    """A signed-in user with the claims of the token that says so."""

    user: User
    payload: Mapping[str, object]


async def require_signed_in_session(
    payload: Annotated[dict[str, str], Depends(get_current_user)],
    user: Annotated[User, Depends(require_signed_in_user)],
) -> SignedInSession:
    """The checked user of :func:`require_signed_in_user`, with their token's claims."""
    return SignedInSession(user=user, payload=payload)


def reject_pending_password_change(*, must_change_password: bool) -> None:
    """Refuse a user who must change an admin-issued password first (403)."""
    if must_change_password:
        raise CodedHTTPException(
            status.HTTP_403_FORBIDDEN,
            ERR_PASSWORD_CHANGE_REQUIRED,
            ERR_CODE_PASSWORD_CHANGE_REQUIRED,
        )


async def require_authenticated_user(
    user: Annotated[User, Depends(require_signed_in_user)],
) -> User:
    """Require an authenticated user who may use the app.

    A user whose password an admin reset is refused with 403
    ``password_change_required`` until they change it.

    Raises:
        HTTPException: 401 if not signed in, 403 if the password must change.
    """
    reject_outside_company(user)
    reject_pending_password_change(must_change_password=user.must_change_password)
    return user


async def require_admin(
    user: Annotated[User, Depends(require_authenticated_user)],
) -> User:
    """Require admin role.

    Args:
        user: Authenticated user.

    Returns:
        Admin user.

    Raises:
        HTTPException: 403 if user is not admin.
    """
    if not user.is_admin():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ERR_ADMIN_REQUIRED,
        )
    return user


async def require_editor_or_admin(
    user: Annotated[User, Depends(require_authenticated_user)],
) -> User:
    """Require editor or admin role.

    Args:
        user: Authenticated user.

    Returns:
        User if role is editor or admin.

    Raises:
        HTTPException: 403 if user is not editor or admin.
    """
    if not (user.is_editor() or user.is_admin()):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Editor or admin access required",
        )
    return user


def require_owner_or_admin(
    resource_owner_id: UUID | None,
    user: User,
) -> None:
    """Check if user is owner of resource or admin.

    Args:
        resource_owner_id: Owner ID of the resource.
        user: Current authenticated user.

    Raises:
        HTTPException: 403 if user is not owner and not admin.
    """
    if user.is_admin():
        return

    if resource_owner_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    if resource_owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not the resource owner",
        )


async def get_optional_user(
    payload: Annotated[dict[str, str] | None, Depends(get_current_user_optional)],
    repo: Annotated[PostgresUserRepository, Depends(get_user_repo)],
) -> User | None:
    """Get authenticated user if present, otherwise None.

    Args:
        payload: Optional JWT payload.
        repo: User repository.

    Returns:
        User entity if authenticated, None otherwise. A user who must change
        the password, or a token from before the last password change, is
        treated as an anonymous visitor.
    """
    if payload is None:
        return None

    user_id = UUID(payload["sub"])
    user = await repo.get_by_id(user_id)

    if user is None or not user.is_active or user.must_change_password:
        return None
    if is_outside_company(user):
        return None

    return user if is_current_token(payload, user) else None


async def user_of_session(connection: HTTPConnection) -> User | None:
    """The user of the caller's valid session, read in a database session of its own.

    A stream keeps its request open, so nothing read here may stay checked out.
    """
    payload = session_payload(connection)
    if payload is None:
        return None
    async with get_session_maker()() as session:
        user = await PostgresUserRepository(session).get_by_id(UUID(payload["sub"]))
    if user is None or not user.is_active:
        return None
    return user if is_current_token(payload, user) else None


__all__ = [
    "get_optional_user",
    "get_request_session",
    "get_user_repo",
    "reject_pending_password_change",
    "require_admin",
    "require_authenticated_user",
    "require_editor_or_admin",
    "require_owner_or_admin",
    "require_signed_in_user",
    "user_of_session",
]
