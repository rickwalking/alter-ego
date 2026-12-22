"""Where business profiles come from."""

from __future__ import annotations

from typing import Protocol

from rag_backend.modules.business_profile.domain.models import BusinessProfile


class BusinessProfileRepository(Protocol):
    """Read access to every profile of this release."""

    def known_keys(self) -> tuple[str, ...]:
        """The known profile keys, sorted."""
        ...

    def get(self, key: str) -> BusinessProfile:
        """The validated profile; raises ``BusinessProfileError`` when unusable."""
        ...


__all__ = ["BusinessProfileRepository"]
