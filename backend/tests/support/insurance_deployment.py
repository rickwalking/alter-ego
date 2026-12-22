"""Run a unit test as the insurance deployment."""

from __future__ import annotations

import pytest

from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import bootstrap, stamp_deployed_profile

INSURANCE_KEY = "seguros-de-vida"


def serve_insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every profile lookup see the insurance deployment."""
    settings = Settings(
        business_profile_key=INSURANCE_KEY, business_profile_allow_draft=True
    )
    monkeypatch.setattr(bootstrap, "get_settings", lambda: settings)


def insurance_project(
    *, content_mode: str = "news_analysis", **fields: object
) -> CarouselProject:
    """A stamped insurance carousel; call after ``serve_insurance``."""
    project = CarouselProject(
        topic="Quem recebe o seguro de vida",
        audience="Adultos",
        niche="Seguros",
        content_mode=content_mode,
        **fields,
    )
    stamp_deployed_profile(project)
    return project


__all__ = ["INSURANCE_KEY", "insurance_project", "serve_insurance"]
