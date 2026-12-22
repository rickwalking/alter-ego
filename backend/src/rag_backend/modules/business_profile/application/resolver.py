"""Resolve the deployment's profile and the profile of a stored carousel."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
    ERR_DRAFT_REFUSED,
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

_FIELD_STATUS = "status"


@dataclass(frozen=True)
class DeploymentChoice:
    """The profile this deployment serves, and whether it may be a draft."""

    key: str = DEFAULT_BUSINESS_PROFILE_KEY
    drafts_allowed: bool = False


@dataclass(frozen=True)
class BusinessProfileResolver:
    """The single place that says who a carousel belongs to."""

    repository: BusinessProfileRepository
    choice: DeploymentChoice

    def deployed(self) -> BusinessProfile:
        """The one profile this deployment serves."""
        return self.repository.get(self.choice.key)

    def resolve(self, key: str | None) -> BusinessProfile:
        """The profile of a stored key; a row without one is a personal carousel.

        An unknown key raises: it never becomes another profile.
        """
        return self.repository.get(DEFAULT_BUSINESS_PROFILE_KEY if key is None else key)

    def validate(self, parts: AvailableParts) -> BusinessProfile:
        """Check every shipped profile and return the deployed one.

        Raises on an invalid file, a part a non-draft profile selects that does
        not exist, an unknown deployment key or a draft where it is not allowed.
        """
        for key in self.repository.known_keys():
            profile = self.repository.get(key)
            missing = missing_parts(profile, parts)
            if missing and profile.status is not ProfileStatus.DRAFT:
                raise missing[0]
        deployed = self.deployed()
        if deployed.status is ProfileStatus.DRAFT and not self.choice.drafts_allowed:
            raise BusinessProfileError(deployed.key, _FIELD_STATUS, ERR_DRAFT_REFUSED)
        return deployed


__all__ = ["BusinessProfileResolver", "DeploymentChoice"]
