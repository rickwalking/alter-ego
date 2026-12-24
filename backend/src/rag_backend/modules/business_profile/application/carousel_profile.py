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
    BusinessProfileError,
    CarouselProfileError,
    ForeignProfileError,
    ModeNotOfferedError,
    PublicationRefusedError,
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

    def stamp(
        self, project: CarouselProject, profile: BusinessProfile | None = None
    ) -> None:
        """Freeze ``profile``, by default the deployment's, on a new carousel."""
        profile = profile or self.resolver.deployed()
        if (
            project.content_mode or DEFAULT_CONTENT_MODE
        ) not in profile.editorial.modes:
            raise ModeNotOfferedError
        project.business_profile_key = profile.key
        project.business_profile_snapshot = freeze(profile)

    def read(self, carousel: ProfiledCarousel) -> BusinessProfile:
        """The profile the carousel was created with, refused when not served here.

        A carousel without a key predates profiles and is a personal one; it reads
        the personal profile and its row is left as it is.
        """
        key = carousel.business_profile_key
        if not self.resolver.choice.serves(key or DEFAULT_BUSINESS_PROFILE_KEY):
            raise ForeignProfileError
        if key is None:
            return self.resolver.resolve(None)
        return thaw(key, carousel.business_profile_snapshot)

    def ensure_cleared(self, carousel: ProfiledCarousel | None) -> None:
        """Raise ``PublicationRefusedError`` unless publishing is allowed now.

        The profile this deployment runs must allow it, and so must the one frozen
        with ``carousel``, which must be that same profile: nothing of a company the
        deployment serves besides its own is published. A profile that cannot be read
        does not allow it. None is a post that belongs to no carousel.
        """
        try:
            cleared = self.resolver.deployed().publication.enabled
            if cleared and carousel is not None:
                own = self.read(carousel)
                is_ours = own.key == self.resolver.choice.key
                cleared = is_ours and own.publication.enabled
        except CarouselProfileError as exc:
            raise PublicationRefusedError(exc.code) from exc
        except BusinessProfileError as exc:
            raise PublicationRefusedError from exc
        if not cleared:
            raise PublicationRefusedError

    def is_cleared(self, carousel: ProfiledCarousel | None) -> bool:
        """Whether publishing is allowed now."""
        try:
            self.ensure_cleared(carousel)
        except PublicationRefusedError:
            return False
        return True


__all__ = ["CarouselProfiles", "ProfiledCarousel"]
