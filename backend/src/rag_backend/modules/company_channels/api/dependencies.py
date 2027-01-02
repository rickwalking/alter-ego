"""The company at work and where its connection is stored, one object per request."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.auth import (
    get_request_session,
    require_editor_or_admin,
)
from rag_backend.domain.models import User
from rag_backend.infrastructure.config.settings import Settings, get_settings
from rag_backend.modules.business_profile import chosen_company_key
from rag_backend.modules.company_channels.connections import CompanyInstagram
from rag_backend.modules.company_channels.domain.errors import NotACompanyStudioError
from rag_backend.modules.company_channels.publications import CompanyPublications


def company_at_work() -> str:
    """The company the signed-in person works in, never one the request names."""
    key = chosen_company_key()
    if key is None:
        raise NotACompanyStudioError
    return key


Session = Annotated[AsyncSession, Depends(get_request_session)]
Company = Annotated[str, Depends(company_at_work)]


@dataclass(frozen=True)
class ChannelWork:
    """A person of a company, who may connect, publish and disconnect."""

    person: Annotated[User, Depends(require_editor_or_admin)]
    session: Session
    company: Company
    settings: Annotated[Settings, Depends(get_settings)]

    @property
    def instagram(self) -> CompanyInstagram:
        """The connection of the company."""
        return CompanyInstagram(self.session, self.settings, self.company)

    @property
    def publications(self) -> CompanyPublications:
        """What the company publishes there."""
        return CompanyPublications(self.session, self.company)


Work = Annotated[ChannelWork, Depends()]

__all__ = ["Session", "Work", "company_at_work"]
