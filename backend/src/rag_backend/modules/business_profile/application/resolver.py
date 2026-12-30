"""Resolve the deployment's profile and the profile of a stored carousel."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
    ERR_DRAFT_REFUSED,
    ERR_TENANT_REPEATED,
    ERR_TENANTS_OF_COMPANY,
)
from rag_backend.modules.business_profile.domain.errors import BusinessProfileError
from rag_backend.modules.business_profile.domain.models import (
    BusinessProfile,
    ProfileStatus,
)
from rag_backend.modules.business_profile.domain.ports import (
    BusinessProfileRepository,
)
from rag_backend.modules.business_profile.domain.references import (
    AvailableParts,
    missing_parts,
)
from rag_backend.modules.business_profile.domain.studio_keys import is_studio_key

_FIELD_STATUS = "status"
_FIELD_TENANTS = "tenants"


@dataclass(frozen=True)
class DeploymentChoice:
    """The profile this deployment serves, and whether it may be a draft.

    ``tenants`` are the companies the personal deployment serves besides its own.
    """

    key: str = DEFAULT_BUSINESS_PROFILE_KEY
    drafts_allowed: bool = False
    tenants: tuple[str, ...] = ()

    def serves(self, key: str) -> bool:
        """Whether carousels of this profile are worked on here."""
        return key == self.key or key in self.tenants or self.made_here(key)

    def made_here(self, key: str) -> bool:
        """Whether it is the key of a company created in the personal studio."""
        return self.key == DEFAULT_BUSINESS_PROFILE_KEY and is_studio_key(key)


@dataclass(frozen=True)
class BusinessProfileResolver:
    """The single place that says who a carousel belongs to."""

    repository: BusinessProfileRepository
    choice: DeploymentChoice

    def deployed(self) -> BusinessProfile:
        """The deployment's own profile."""
        return self.repository.get(self.choice.key)

    def tenants(self) -> tuple[BusinessProfile, ...]:
        """The companies served besides the deployment's own, in the listed order."""
        return tuple(self.repository.get(key) for key in self.choice.tenants)

    def resolve(self, key: str | None) -> BusinessProfile:
        """The profile of a stored key; a row without one is a personal carousel.

        An unknown key raises: it never becomes another profile.
        """
        return self.repository.get(DEFAULT_BUSINESS_PROFILE_KEY if key is None else key)

    def validate(self, parts: AvailableParts) -> BusinessProfile:
        """Check every shipped profile and return the deployed one.

        Raises on an invalid file, a part a non-draft profile selects that does
        not exist, an unknown served key or a draft where it is not allowed.
        """
        for key in self.repository.known_keys():
            profile = self.repository.get(key)
            missing = missing_parts(profile, parts)
            if missing and profile.status is not ProfileStatus.DRAFT:
                raise missing[0]
        for served in self._served():
            if served.status is ProfileStatus.DRAFT and not self.choice.drafts_allowed:
                raise BusinessProfileError(served.key, _FIELD_STATUS, ERR_DRAFT_REFUSED)
        return self.deployed()

    def _served(self) -> Iterator[BusinessProfile]:
        """Every served profile; raises on a list this deployment may not have."""
        key, tenants = self.choice.key, self.choice.tenants
        yield self.deployed()
        if tenants and key != DEFAULT_BUSINESS_PROFILE_KEY:
            raise BusinessProfileError(key, _FIELD_TENANTS, ERR_TENANTS_OF_COMPANY)
        seen = {key}
        for tenant in tenants:
            if tenant in seen:
                reason = ERR_TENANT_REPEATED.format(value=tenant)
                raise BusinessProfileError(key, _FIELD_TENANTS, reason)
            seen.add(tenant)
        yield from self.tenants()


__all__ = ["BusinessProfileResolver", "DeploymentChoice"]
