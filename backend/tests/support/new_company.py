"""A made-up company added to the served ones, with no settings of its own."""

from __future__ import annotations

import shutil
from functools import partial
from pathlib import Path

import pytest
import yaml

from rag_backend.modules.business_profile import bootstrap, tenants
from rag_backend.modules.business_profile.infrastructure.starter_kit_files import (
    STARTER_KITS_DIR,
    starter_material,
)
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
    _ship_starter_kit(monkeypatch, directory / "starter_kits")


def _ship_starter_kit(monkeypatch: pytest.MonkeyPatch, kits: Path) -> None:
    """Every company ships its first texts with its profile."""
    shutil.copytree(STARTER_KITS_DIR, kits)
    kit = yaml.safe_load((kits / f"{TEST_COMPANY}.yaml").read_text(encoding="utf-8"))
    kit["profile_key"] = NEW_COMPANY
    (kits / f"{NEW_COMPANY}.yaml").write_text(
        yaml.safe_dump(kit, allow_unicode=True), encoding="utf-8"
    )
    material = partial(starter_material, directory=kits)
    for module in (bootstrap, tenants):
        monkeypatch.setattr(module, "starter_material", material)


__all__ = ["NEW_COMPANY", "add_new_company"]
