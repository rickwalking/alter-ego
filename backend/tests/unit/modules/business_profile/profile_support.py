"""Builders of profile documents and files for the business profile tests."""

from __future__ import annotations

import copy
from pathlib import Path

import yaml

from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    PROFILES_DIR,
)

INSURANCE_KEY = "seguros-de-vida"


def insurance_document() -> dict[str, object]:
    """The shipped insurance profile as a plain document a test may edit."""
    text = (PROFILES_DIR / f"{INSURANCE_KEY}.yaml").read_text(encoding="utf-8")
    return copy.deepcopy(yaml.safe_load(text))


def set_field(document: dict[str, object], path: str, value: object) -> None:
    """Set the dotted ``path`` in ``document``."""
    *parents, last = path.split(".")
    node = document
    for parent in parents:
        node = node[parent]
    node[last] = value


def write_profile(directory: Path, document: dict[str, object]) -> Path:
    """Write ``document`` as ``<key>.yaml`` in ``directory``."""
    path = directory / f"{document['key']}.yaml"
    path.write_text(yaml.safe_dump(document, allow_unicode=True), encoding="utf-8")
    return path
