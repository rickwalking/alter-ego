"""Switch publication on or off for a profile, as an edited profile file would."""

from __future__ import annotations

import pytest

from rag_backend.modules.business_profile import BusinessProfile, bootstrap


class _Edited:
    """The shipped profiles, with ``publication.enabled`` of one of them replaced."""

    def __init__(self, key: str, enabled: bool) -> None:
        self._shipped = bootstrap._repository()
        self._key = key
        self._enabled = enabled

    def known_keys(self) -> tuple[str, ...]:
        return self._shipped.known_keys()

    def get(self, key: str) -> BusinessProfile:
        profile = self._shipped.get(key)
        if key != self._key:
            return profile
        publication = profile.publication.model_copy(update={"enabled": self._enabled})
        return profile.model_copy(update={"publication": publication})


def set_publication(
    monkeypatch: pytest.MonkeyPatch, *, enabled: bool, key: str = "pedro"
) -> None:
    """Every later lookup of ``key`` sees publication ``enabled``."""
    edited = _Edited(key, enabled)
    monkeypatch.setattr(bootstrap, "_repository", lambda: edited)


__all__ = ["set_publication"]
