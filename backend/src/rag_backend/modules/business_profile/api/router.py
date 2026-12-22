"""``GET /business-profile``: the one profile this deployment serves.

The deployment chooses the profile. Nothing in a request can, so the route takes
no parameter.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from rag_backend.api.dependencies.roles import get_current_user
from rag_backend.infrastructure.config.settings import Settings, get_settings
from rag_backend.modules.business_profile.api.schemas import BusinessProfileResponse
from rag_backend.modules.business_profile.bootstrap import (
    build_business_profile_resolver,
)
from rag_backend.modules.business_profile.constants import (
    BUSINESS_PROFILE_TAG,
    PATH_BUSINESS_PROFILE,
)

router = APIRouter(
    tags=[BUSINESS_PROFILE_TAG], dependencies=[Depends(get_current_user)]
)


@router.get(
    PATH_BUSINESS_PROFILE,
    response_model=BusinessProfileResponse,
    summary="Get the deployment's business profile",
)
async def get_business_profile(
    settings: Annotated[Settings, Depends(get_settings)],
) -> BusinessProfileResponse:
    """The deployment's profile, without persona, prompts or gates."""
    profile = build_business_profile_resolver(settings).deployed()
    return BusinessProfileResponse(
        key=profile.key,
        display_name=profile.display_name,
        status=profile.status,
        modes=list(profile.editorial.modes),
        publication_enabled=profile.publication.enabled,
    )


__all__ = ["router"]
