"""Composition root of the business profile module."""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.config.settings import Settings, get_settings
from rag_backend.modules.business_profile.application.carousel_profile import (
    CarouselProfiles,
    ProfiledCarousel,
)
from rag_backend.modules.business_profile.application.resolver import (
    BusinessProfileResolver,
    DeploymentChoice,
)
from rag_backend.modules.business_profile.application.starter_review import (
    StarterMaterial,
    check_approval_to_publish,
)
from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
    ERR_NO_STARTER_KIT,
    SEED_SOURCE_TYPE,
)
from rag_backend.modules.business_profile.domain.errors import BusinessProfileError
from rag_backend.modules.business_profile.domain.models import BusinessProfile
from rag_backend.modules.business_profile.domain.references import AvailableParts
from rag_backend.modules.business_profile.infrastructure.source_texts import (
    shipped_parts,
)
from rag_backend.modules.business_profile.infrastructure.starter_kit_files import (
    starter_material,
)
from rag_backend.modules.business_profile.infrastructure.starter_seed import (
    SeedReport,
    StarterKitSeeder,
)
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    YamlBusinessProfileRepository,
)

_FIELD_KIT = "starter_kit"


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
    profile = build_business_profile_resolver(settings).validate(AvailableParts())
    check_approval_to_publish(profile, starter_material(profile))
    return profile


def _carousel_profiles() -> CarouselProfiles:
    return CarouselProfiles(build_business_profile_resolver(get_settings()))


def deployed_profile() -> BusinessProfile:
    """The one profile this deployment serves."""
    return _carousel_profiles().resolver.deployed()


def stamp_deployed_profile(project: CarouselProject) -> None:
    """Freeze this deployment's profile on a new carousel, before it is stored.

    Raises ``ModeNotOfferedError`` when the profile does not publish its mode.
    """
    _carousel_profiles().stamp(project)


def carousel_profile(carousel: ProfiledCarousel) -> BusinessProfile:
    """The profile a stored carousel was created with.

    Raises ``ForeignProfileError`` when another deployment serves that profile.
    """
    return _carousel_profiles().read(carousel)


def seed_sources(profile: BusinessProfile) -> list[dict[str, str]]:
    """The profile's own sources that this release ships, one per part."""
    return [
        {
            "title": f"{seed.title}: {part.subject}",
            "content": part.text,
            "source_type": SEED_SOURCE_TYPE,
            "url": str(seed.url),
        }
        for seed in profile.sources.seed
        for part in shipped_parts(str(seed.url))
    ]


def deployed_starter_material() -> StarterMaterial:
    """The deployed profile's starter kit; raises when it has none."""
    profile = deployed_profile()
    material = starter_material(profile)
    if material is None:
        raise BusinessProfileError(profile.key, _FIELD_KIT, ERR_NO_STARTER_KIT)
    return material


async def seed_starter_kit(session: AsyncSession) -> SeedReport:
    """Store the deployed profile's persona and rubric; the caller commits."""
    return await StarterKitSeeder(session).seed(deployed_starter_material())


__all__ = [
    "build_business_profile_resolver",
    "carousel_profile",
    "deployed_profile",
    "deployed_starter_material",
    "seed_sources",
    "seed_starter_kit",
    "stamp_deployed_profile",
    "validate_business_profile",
]
