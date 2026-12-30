"""What the endpoints of the companies work with, one object for each request."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.auth import (
    get_request_session,
    get_user_repo,
    require_admin,
)
from rag_backend.api.dependencies.identity import get_identity_service
from rag_backend.domain.models import User
from rag_backend.modules.identity import IdentityServices, UserRepository

Session = Annotated[AsyncSession, Depends(get_request_session)]


@dataclass(frozen=True)
class Inviting:
    """The owner who invites, and where the invitation is stored."""

    owner: Annotated[User, Depends(require_admin)]
    session: Session
    users: Annotated[UserRepository, Depends(get_user_repo)]


@dataclass(frozen=True)
class Joining:
    """Where a guest's studio and user are stored, in one transaction."""

    session: Session
    users: Annotated[UserRepository, Depends(get_user_repo)]
    identity: Annotated[IdentityServices, Depends(get_identity_service)]


__all__ = ["Inviting", "Joining", "Session"]
