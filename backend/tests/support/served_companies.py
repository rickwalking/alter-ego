"""Run a unit test as the personal deployment that also serves companies."""

from __future__ import annotations

import pytest

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import bootstrap

TEST_COMPANY = "seguros-teste"


def serve_companies(monkeypatch: pytest.MonkeyPatch, keys: str = TEST_COMPANY) -> None:
    """Make every profile lookup see a personal deployment that serves ``keys``."""
    settings = Settings(business_profile_tenants=keys)
    monkeypatch.setattr(bootstrap, "get_settings", lambda: settings)


__all__ = ["TEST_COMPANY", "serve_companies"]
