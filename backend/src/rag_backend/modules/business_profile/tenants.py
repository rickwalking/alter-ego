"""The companies the personal deployment serves besides its own.

Everything here reads the choice of the current request; without one it is about the
deployment's own profile. A stored carousel never asks the choice: ``carousel_profile``
reads the profile stored on it.
"""

from __future__ import annotations

from collections.abc import Collection

from sqlalchemy import ColumnElement, Select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.visual_templates import PictureChoice
from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import bootstrap
from rag_backend.modules.business_profile.application.carousel_profile import (
    ProfiledCarousel,
)
from rag_backend.modules.business_profile.application.chosen_company import (
    chosen_company_key,
    chosen_studio_profile,
    works_as_member,
)
from rag_backend.modules.business_profile.application.picture_choice import (
    refuse_without_cover_choice,
    with_cover,
    with_pictures,
)
from rag_backend.modules.business_profile.application.resolver import (
    BusinessProfileResolver,
)
from rag_backend.modules.business_profile.application.starter_review import (
    StarterMaterial,
)
from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
    DOCUMENTS_UNUSED,
    ERR_NO_STARTER_KIT,
    ERR_TENANT_NAMES,
)
from rag_backend.modules.business_profile.domain.errors import (
    BusinessProfileError,
    CompanyNotServedError,
    NotInCompanyError,
)
from rag_backend.modules.business_profile.domain.models import (
    BusinessProfile,
    CoverPhoto,
    StarterRubric,
)
from rag_backend.modules.business_profile.domain.studio_keys import (
    STUDIO_ROW_PREFIX,
    is_studio_key,
    studio_key_of_row,
)
from rag_backend.modules.business_profile.infrastructure.company_rows import (
    any_outside,
    carousels_of,
    ids_outside,
    personas_without,
    rubric_started_with,
    rubrics_made_by,
    rubrics_without,
)
from rag_backend.modules.business_profile.infrastructure.starter_kit_files import (
    starter_material,
)
from rag_backend.modules.business_profile.infrastructure.starter_seed import (
    StarterKitSeeder,
)
from rag_backend.modules.business_profile.infrastructure.studio_starter import (
    studio_rubric,
)

_FIELD_KIT = "starter_kit"
_FIELD_NAMES = "identity.persona_name"


def chosen_profile() -> BusinessProfile:
    """The company chosen for this request, else the deployment's own profile."""
    studio, key = chosen_studio_profile(), chosen_company_key()
    if studio is not None:
        return studio
    resolver = bootstrap.current_resolver()
    return resolver.deployed() if key is None else resolver.repository.get(key)


def served_companies() -> tuple[BusinessProfile, ...]:
    """The deployment's own profile, then the listed companies it also serves.

    The companies created in the studio are read from the database instead.
    """
    resolver = bootstrap.current_resolver()
    return (resolver.deployed(), *resolver.tenants())


def serves_companies() -> bool:
    """Whether companies may work here besides the deployment's own profile."""
    return bootstrap.current_resolver().choice.key == DEFAULT_BUSINESS_PROFILE_KEY


def works_as_company() -> bool:
    """Whether the request works as a company other than the deployment's own."""
    return chosen_company_key() is not None


def checked_choice(key: str) -> str | None:
    """The listed company to bind for ``key``; None for the deployment's own profile.

    Raises ``CompanyNotServedError`` for any other value.
    """
    choice = bootstrap.current_resolver().choice
    if key == choice.key:
        return None
    if key not in choice.tenants:
        raise CompanyNotServedError
    return key


def checked_member_company(key: str) -> str:
    """The listed company of one of its own users, when it is still served here.

    Raises ``CompanyNotServedError`` otherwise: the user then has nothing here, and
    never the deployment's own studio.
    """
    if key not in {profile.key for profile in bootstrap.current_resolver().tenants()}:
        raise CompanyNotServedError
    return key


def carousel_company_key(carousel: ProfiledCarousel) -> str:
    """The key of the company the carousel belongs to."""
    return carousel.business_profile_key or DEFAULT_BUSINESS_PROFILE_KEY


def is_tenant_carousel(carousel: ProfiledCarousel) -> bool:
    """Whether the carousel belongs to a company other than the deployment's own."""
    return carousel_company_key(carousel) != bootstrap.current_resolver().choice.key


def company_opens(carousel: ProfiledCarousel) -> bool | None:
    """Whether the company alone decides who opens the carousel, and how.

    A company's user opens every carousel of the company and no other. For anyone else
    the answer is None, and the caller asks who owns the carousel.
    """
    if not works_as_member():
        return None
    return carousel_company_key(carousel) == chosen_company_key()


def refuse_tenant_carousel(carousel: ProfiledCarousel) -> None:
    """Raise ``NotInCompanyError`` where only the owner's material may be used."""
    if is_tenant_carousel(carousel):
        raise NotInCompanyError


def stamp_chosen_profile(
    project: CarouselProject,
    pictures: PictureChoice | None = None,
    cover: CoverPhoto | None = None,
) -> None:
    """Freeze the chosen profile on a new carousel, before it is stored.

    Raises ``ModeNotOfferedError`` when the profile does not publish its mode, and a
    ``PictureChoiceError`` when its slides cannot show the ``pictures`` asked for or
    its studio takes no ``cover``.
    """
    profile = with_cover(with_pictures(chosen_profile(), project, pictures), cover)
    bootstrap.carousel_profiles().stamp(project, profile)


def leave_documents_out(project: CarouselProject) -> None:
    """Note on a new carousel that the company's documents are not for it.

    The personal studio has no such documents, so nothing is noted there.
    """
    if not is_tenant_carousel(project):
        return
    profiles = bootstrap.carousel_profiles()
    profile = profiles.read(project)
    sources = profile.sources.model_copy(update={"documents": DOCUMENTS_UNUSED})
    profiles.stamp(project, profile.model_copy(update={"sources": sources}))


def documents_company(carousel: ProfiledCarousel) -> str | None:
    """The company whose documents the carousel may use, as both were stored.

    None for a carousel of the personal studio, and for one created without them.
    """
    if not is_tenant_carousel(carousel):
        return None
    profile = bootstrap.carousel_profiles().read(carousel)
    if profile.sources.documents == DOCUMENTS_UNUSED:
        return None
    return carousel_company_key(carousel)


def refuse_cover_choice() -> None:
    """Raise ``CoverNotAChoiceError`` where this request cannot choose a cover."""
    refuse_without_cover_choice(chosen_profile())


def chosen_carousels() -> ColumnElement[bool]:
    """The SQL condition for the carousels a list may show."""
    return carousels_of(chosen_company_key() or bootstrap.current_resolver().choice.key)


def hidden_carousel_ids() -> Select[tuple[str]]:
    """The ids of the carousels a list may not show, for rows that only name one."""
    return ids_outside(chosen_company_key() or bootstrap.current_resolver().choice.key)


async def names_hidden_carousel(ids: Collection[str]) -> bool:
    """Whether one of ``ids`` is a carousel the request may not see."""
    own = bootstrap.current_resolver().choice.key
    return await any_outside(ids, chosen_company_key() or own)


def _materials(resolver: BusinessProfileResolver) -> dict[str, StarterMaterial]:
    """The starter kit of each company served besides the deployment's own."""
    found = {}
    for profile in resolver.tenants():
        material = starter_material(profile)
        if material is None:
            raise BusinessProfileError(profile.key, _FIELD_KIT, ERR_NO_STARTER_KIT)
        found[profile.key] = material
    return found


def _persona_names(resolver: BusinessProfileResolver) -> dict[str, str]:
    return {
        profile.identity.persona_name.lower(): profile.key
        for profile in resolver.tenants()
    }


def _rubric_names(resolver: BusinessProfileResolver) -> dict[str, str]:
    return {
        material.kit.rubric.name.lower(): key
        for key, material in _materials(resolver).items()
    }


def check_tenants(settings: Settings) -> None:
    """Startup check: each company has a kit, and its rows a name of their own."""
    resolver = bootstrap.build_business_profile_resolver(settings)
    choice, personas = resolver.choice, _persona_names(resolver)
    distinct = len(personas) == len(_rubric_names(resolver)) == len(choice.tenants)
    own = resolver.deployed().identity.persona_name.lower()
    if not distinct or own in personas:
        raise BusinessProfileError(choice.key, _FIELD_NAMES, ERR_TENANT_NAMES)


def own_personas() -> ColumnElement[bool]:
    """The SQL condition for the personas that are not a served company's."""
    return personas_without(_persona_names(bootstrap.current_resolver()))


def own_rubrics() -> ColumnElement[bool]:
    """The SQL condition for the rubrics that are not a served company's."""
    return rubrics_without(_rubric_names(bootstrap.current_resolver()))


def starting_rubric(profile: BusinessProfile) -> StarterRubric | None:
    """What a served company starts with; None for the deployment's own profile."""
    if is_studio_key(profile.key):
        return studio_rubric(profile.key)
    material = _materials(bootstrap.current_resolver()).get(profile.key)
    return None if material is None else material.kit.rubric


def offered_rubrics() -> ColumnElement[bool]:
    """The SQL condition for the rubrics a carousel of this request may be made with."""
    profile = chosen_profile()
    first = starting_rubric(profile)
    if first is None:
        return own_rubrics()
    return or_(rubric_started_with(first.name), rubrics_made_by(profile.key))


def persona_name_fits(name: str, key: str) -> bool:
    """Whether the persona called ``name`` may be used by the profile ``key``."""
    studio = studio_key_of_row(name)
    if studio is not None:
        return studio == key
    resolver = bootstrap.current_resolver()
    return _persona_names(resolver).get(name.lower(), resolver.choice.key) == key


def is_own_persona(name: str) -> bool:
    """Whether the persona called ``name`` is not a served company's."""
    return persona_name_fits(name, bootstrap.current_resolver().choice.key)


def may_name_own_rubric(name: str) -> bool:
    """Whether the owner may call a rubric ``name``: no company starts with one."""
    asked = name.strip().lower()
    if asked.startswith(STUDIO_ROW_PREFIX):
        return False
    return asked not in _rubric_names(bootstrap.current_resolver())


async def ensure_company_rows(session: AsyncSession) -> None:
    """Store the chosen company's persona and rubric once; the caller commits.

    The rubric is never the default one, which is the owner's.
    """
    profile, seeder = chosen_profile(), StarterKitSeeder(session, may_be_default=False)
    if is_studio_key(profile.key):
        await seeder.store(profile, studio_rubric(profile.key))
        return
    material = _materials(bootstrap.current_resolver()).get(profile.key)
    if material is not None:
        await seeder.seed(material)


async def follow_studio_profile(
    session: AsyncSession, profile: BusinessProfile
) -> None:
    """Write how a studio company sounds now to its persona; the caller commits.

    A company without a carousel has no persona yet and gets it with the first one.
    """
    await StarterKitSeeder(session, may_be_default=False).rewrite(profile)


__all__ = [
    "carousel_company_key",
    "check_tenants",
    "checked_choice",
    "checked_member_company",
    "chosen_carousels",
    "chosen_profile",
    "company_opens",
    "documents_company",
    "ensure_company_rows",
    "follow_studio_profile",
    "hidden_carousel_ids",
    "is_own_persona",
    "is_tenant_carousel",
    "leave_documents_out",
    "may_name_own_rubric",
    "names_hidden_carousel",
    "offered_rubrics",
    "own_personas",
    "own_rubrics",
    "persona_name_fits",
    "refuse_cover_choice",
    "refuse_tenant_carousel",
    "served_companies",
    "serves_companies",
    "stamp_chosen_profile",
    "starting_rubric",
    "works_as_company",
]
