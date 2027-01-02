"""What the endpoints of the companies work with, one object for each request."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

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
from rag_backend.modules.studio_companies.rubrics import company_at_work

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


@dataclass(frozen=True)
class CompanyWork:
    """The company whose own rubrics or documents are read or added to."""

    session: Session
    company: Annotated[str, Depends(company_at_work)]


@dataclass(frozen=True)
class OneRubric(CompanyWork):
    """One rubric of the company, by the id in the path."""

    rubric_id: UUID


__all__ = ["CompanyWork", "Inviting", "Joining", "OneRubric", "Session"]
