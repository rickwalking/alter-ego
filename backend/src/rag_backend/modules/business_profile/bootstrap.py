"""Composition root of the business profile module."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from sqlalchemy import ColumnElement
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
from rag_backend.modules.business_profile.infrastructure.publication_records import (
    PublicationRefusal,
    add_refusal,
    carousel_of,
    cleared_carousels,
    store_refusal,
)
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

if TYPE_CHECKING:
    from rag_backend.infrastructure.database.models.blog_post import BlogPostModel

_FIELD_KIT = "starter_kit"


@lru_cache(maxsize=1)
def _repository() -> YamlBusinessProfileRepository:
    return YamlBusinessProfileRepository()


def _listed(keys: str) -> tuple[str, ...]:
    return tuple(key.strip() for key in keys.split(",") if key.strip())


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
            tenants=_listed(settings.business_profile_tenants),
        ),
    )


def serves_personal_profile(settings: Settings) -> bool:
    """Whether this is the personal deployment; an unset key means it is."""
    choice = build_business_profile_resolver(settings).choice
    return choice.key == DEFAULT_BUSINESS_PROFILE_KEY


def validate_business_profile(settings: Settings) -> BusinessProfile:
    """Startup check of every shipped profile and of the deployment's choice."""
    profile = build_business_profile_resolver(settings).validate(AvailableParts())
    check_approval_to_publish(profile, starter_material(profile))
    return profile


def current_resolver() -> BusinessProfileResolver:
    """The deployment's choice, read from the current settings."""
    return build_business_profile_resolver(get_settings())


def carousel_profiles() -> CarouselProfiles:
    """The profile rules of this deployment's carousels."""
    return CarouselProfiles(current_resolver())


def deployed_profile() -> BusinessProfile:
    """The deployment's own profile, whatever company is chosen."""
    return carousel_profiles().resolver.deployed()


def stamp_deployed_profile(project: CarouselProject) -> None:
    """Freeze this deployment's profile on a new carousel, before it is stored.

    Raises ``ModeNotOfferedError`` when the profile does not publish its mode.
    """
    carousel_profiles().stamp(project)


def carousel_profile(carousel: ProfiledCarousel) -> BusinessProfile:
    """The profile a stored carousel was created with.

    Raises ``ForeignProfileError`` when this deployment does not serve that profile.
    """
    return carousel_profiles().read(carousel)


def ensure_profile_can_publish(carousel: ProfiledCarousel | None = None) -> None:
    """Raise ``PublicationRefusedError`` unless this deployment may publish now.

    Every publish path calls it: with the carousel where there is one, and without
    it right before the call to the provider.
    """
    carousel_profiles().ensure_cleared(carousel)


def may_publish(carousel: ProfiledCarousel | None = None) -> bool:
    """Whether the carousel, or a post without one, may be public now."""
    return carousel_profiles().is_cleared(carousel)


async def ensure_post_can_publish(session: AsyncSession, post: BlogPostModel) -> None:
    """The same check for a blog post, with the carousel it comes from."""
    ensure_profile_can_publish(await carousel_of(session, post))


async def post_may_publish(session: AsyncSession, post: BlogPostModel) -> bool:
    """Whether a blog post, and the carousel it comes from, may be public now."""
    return may_publish(await carousel_of(session, post))


def publishable_carousels() -> ColumnElement[bool]:
    """The SQL condition for the carousels public pages may show."""
    return cleared_carousels(carousel_profiles())


def record_publication_refusal(
    session: AsyncSession, refusal: PublicationRefusal
) -> None:
    """Stage the audit row of a refused publication; the caller commits."""
    add_refusal(session, carousel_profiles().resolver.choice.key, refusal)


async def audit_refused_request(refusal: PublicationRefusal) -> None:
    """Store the refusal of a publication an API request asked for."""
    await store_refusal(carousel_profiles().resolver.choice.key, refusal)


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
    "PublicationRefusal",
    "audit_refused_request",
    "build_business_profile_resolver",
    "carousel_profile",
    "carousel_profiles",
    "deployed_profile",
    "deployed_starter_material",
    "ensure_post_can_publish",
    "ensure_profile_can_publish",
    "may_publish",
    "post_may_publish",
    "publishable_carousels",
    "record_publication_refusal",
    "seed_sources",
    "seed_starter_kit",
    "serves_personal_profile",
    "stamp_deployed_profile",
    "validate_business_profile",
]
