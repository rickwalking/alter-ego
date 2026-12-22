"""Composition root of the business profile module."""

from __future__ import annotations

from functools import lru_cache

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile.application.resolver import (
    BusinessProfileResolver,
    DeploymentChoice,
)
from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
)
from rag_backend.modules.business_profile.domain.models import BusinessProfile
from rag_backend.modules.business_profile.domain.references import AvailableParts
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    YamlBusinessProfileRepository,
)


@lru_cache(maxsize=1)
def _repository() -> YamlBusinessProfileRepository:
    return YamlBusinessProfileRepository()


def build_business_profile_resolver(settings: Settings) -> BusinessProfileResolver:
    """The resolver for this deployment.

    An empty ``BUSINESS_PROFILE_KEY`` counts as unset, because compose files pass
    unset variables as empty strings. A production-like environment never serves a
    draft, whatever ``BUSINESS_PROFILE_ALLOW_DRAFT`` says.
    """
    return BusinessProfileResolver(
        repository=_repository(),
        choice=DeploymentChoice(
            key=settings.business_profile_key.strip() or DEFAULT_BUSINESS_PROFILE_KEY,
            drafts_allowed=(
                settings.business_profile_allow_draft
                and not settings.is_production_like
            ),
        ),
    )


def validate_business_profile(settings: Settings) -> BusinessProfile:
    """Startup check of every shipped profile and of the deployment's choice."""
    return build_business_profile_resolver(settings).validate(AvailableParts())


__all__ = ["build_business_profile_resolver", "validate_business_profile"]
