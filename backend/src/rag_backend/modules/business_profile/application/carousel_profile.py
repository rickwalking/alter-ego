"""Stamp a new carousel with its profile and read it back later."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from rag_backend.domain.constants.content_mode import DEFAULT_CONTENT_MODE
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile.application.resolver import (
    BusinessProfileResolver,
)
from rag_backend.modules.business_profile.constants import (
    DEFAULT_BUSINESS_PROFILE_KEY,
)
from rag_backend.modules.business_profile.domain.errors import (
    ForeignProfileError,
    ModeNotOfferedError,
)
from rag_backend.modules.business_profile.domain.models import BusinessProfile
from rag_backend.modules.business_profile.domain.snapshot import (
    ProfileSnapshot,
    freeze,
    thaw,
)


class ProfiledCarousel(Protocol):
    """A carousel row or entity: the two values that say who it belongs to."""

    @property
    def business_profile_key(self) -> str | None:
        """The profile key; None on a carousel created before profiles existed."""
        ...

    @property
    def business_profile_snapshot(self) -> ProfileSnapshot | None:
        """The frozen profile."""
        ...


@dataclass(frozen=True)
class CarouselProfiles:
    """The profile rules of this deployment's carousels."""

    resolver: BusinessProfileResolver

    def stamp(self, project: CarouselProject) -> None:
        """Freeze the deployment's profile on a carousel about to be created."""
        profile = self.resolver.deployed()
        if (
            project.content_mode or DEFAULT_CONTENT_MODE
        ) not in profile.editorial.modes:
            raise ModeNotOfferedError
        project.business_profile_key = profile.key
        project.business_profile_snapshot = freeze(profile)

    def read(self, carousel: ProfiledCarousel) -> BusinessProfile:
        """The profile the carousel was created with, refused when it is not ours.

        A carousel without a key predates profiles and is a personal one; it reads
        the personal profile and its row is left as it is.
        """
        key = carousel.business_profile_key
        if (key or DEFAULT_BUSINESS_PROFILE_KEY) != self.resolver.choice.key:
            raise ForeignProfileError
        if key is None:
            return self.resolver.resolve(None)
        return thaw(key, carousel.business_profile_snapshot)


__all__ = ["CarouselProfiles", "ProfiledCarousel"]
