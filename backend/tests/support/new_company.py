"""A made-up company added to the served ones, with no settings of its own."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from rag_backend.modules.business_profile import bootstrap
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    PROFILES_DIR,
    YamlBusinessProfileRepository,
)
from tests.support.served_companies import TEST_COMPANY
from tests.unit.modules.business_profile.profile_support import (
    set_field,
    write_profile,
)

NEW_COMPANY = "mercado-aurora"
_NAME = "Mercado Aurora"


def add_new_company(monkeypatch: pytest.MonkeyPatch, directory: Path) -> None:
    """Ship the profile files plus the one of ``NEW_COMPANY``, from ``directory``."""
    profiles = directory / "profiles"
    shutil.copytree(PROFILES_DIR, profiles)
    document = yaml.safe_load(
        (profiles / f"{TEST_COMPANY}.yaml").read_text(encoding="utf-8")
    )
    for path in ("display_name", "identity.persona_name", "identity.creator_name"):
        set_field(document, path, _NAME)
    set_field(document, "key", NEW_COMPANY)
    set_field(document, "identity.handle", "mercado.aurora")
    write_profile(profiles, document)
    repository = YamlBusinessProfileRepository(profiles)
    monkeypatch.setattr(bootstrap, "_repository", lambda: repository)


__all__ = ["NEW_COMPANY", "add_new_company"]
