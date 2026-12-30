"""``GET /business-profile``: the profile the studio works with.

It is the deployment's own, the company an administrator chose, or the company of the
user who asks.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from rag_backend.api.dependencies.roles import get_current_user
from rag_backend.modules.business_profile.api.schemas import BusinessProfileResponse
from rag_backend.modules.business_profile.bootstrap import current_resolver
from rag_backend.modules.business_profile.constants import (
    BUSINESS_PROFILE_TAG,
    PATH_BUSINESS_PROFILE,
)
from rag_backend.modules.business_profile.tenants import chosen_profile

router = APIRouter(
    tags=[BUSINESS_PROFILE_TAG], dependencies=[Depends(get_current_user)]
)


@router.get(
    PATH_BUSINESS_PROFILE,
    response_model=BusinessProfileResponse,
    summary="Get the business profile the studio works with",
)
async def get_business_profile() -> BusinessProfileResponse:
    """What the studio shows and preselects, without prompts or phrase lists."""
    profile, own = chosen_profile(), current_resolver().choice.key
    return BusinessProfileResponse.of(profile, publishes=profile.key == own)


__all__ = ["router"]
