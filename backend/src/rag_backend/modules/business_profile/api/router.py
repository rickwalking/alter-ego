"""``GET /business-profile``: the profile the studio works with.

It is the deployment's own, or the company an administrator chose among those the
deployment serves. ``GET /business-profile/choices`` lists them.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from rag_backend.api.dependencies.auth import require_admin
from rag_backend.api.dependencies.roles import get_current_user
from rag_backend.infrastructure.config.settings import Settings, get_settings
from rag_backend.modules.business_profile.api.schemas import (
    BusinessProfileResponse,
    CompanyChoiceResponse,
)
from rag_backend.modules.business_profile.application.chosen_company import (
    chosen_company_key,
)
from rag_backend.modules.business_profile.bootstrap import (
    build_business_profile_resolver,
)
from rag_backend.modules.business_profile.constants import (
    BUSINESS_PROFILE_TAG,
    PATH_BUSINESS_PROFILE,
    PATH_BUSINESS_PROFILE_CHOICES,
)
from rag_backend.modules.business_profile.tenants import served_companies

router = APIRouter(
    tags=[BUSINESS_PROFILE_TAG], dependencies=[Depends(get_current_user)]
)


@router.get(
    PATH_BUSINESS_PROFILE,
    response_model=BusinessProfileResponse,
    summary="Get the business profile the studio works with",
)
async def get_business_profile(
    settings: Annotated[Settings, Depends(get_settings)],
) -> BusinessProfileResponse:
    """What the studio shows and preselects, without prompts or phrase lists."""
    resolver = build_business_profile_resolver(settings)
    profile = resolver.working_as(chosen_company_key())
    return BusinessProfileResponse.of(
        profile, publishes=profile.key == resolver.choice.key
    )


@router.get(
    PATH_BUSINESS_PROFILE_CHOICES,
    response_model=list[CompanyChoiceResponse],
    dependencies=[Depends(require_admin)],
    summary="List the companies an administrator can choose",
)
async def list_company_choices() -> list[CompanyChoiceResponse]:
    """The deployment's own profile first, then the companies it also serves."""
    return [
        CompanyChoiceResponse(key=company.key, display_name=company.display_name)
        for company in served_companies()
    ]


__all__ = ["router"]
