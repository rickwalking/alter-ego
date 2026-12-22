"""Response of the business profile endpoint."""

from __future__ import annotations

from pydantic import BaseModel

from rag_backend.modules.business_profile.domain.models import ProfileStatus


class BusinessProfileResponse(BaseModel):
    """What the studio needs to know about the deployment's profile."""

    key: str
    display_name: str
    status: ProfileStatus
    modes: list[str]
    publication_enabled: bool


__all__ = ["BusinessProfileResponse"]
