"""Starter kits read from one YAML file per profile."""

from __future__ import annotations

from pathlib import Path

from rag_backend.modules.business_profile.application.starter_review import (
    StarterMaterial,
)
from rag_backend.modules.business_profile.constants import ERR_KEY_MISMATCH
from rag_backend.modules.business_profile.domain.errors import BusinessProfileError
from rag_backend.modules.business_profile.domain.models import (
    BusinessProfile,
    StarterKit,
)
from rag_backend.modules.business_profile.infrastructure.source_texts import (
    shipped_parts,
)
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    load_document,
)

STARTER_KITS_DIR = Path(__file__).parent / "starter_kits"
_FIELD_KEY = "profile_key"


def load_starter_kit(path: Path) -> StarterKit:
    """Parse and validate one kit; its file is named after its profile."""
    kit = load_document(path, StarterKit)
    if kit.profile_key != path.stem:
        raise BusinessProfileError(path.name, _FIELD_KEY, ERR_KEY_MISMATCH)
    return kit


def starter_material(
    profile: BusinessProfile, directory: Path = STARTER_KITS_DIR
) -> StarterMaterial | None:
    """The profile with its kit and shipped sources; None when it has no kit."""
    path = directory / f"{profile.key}.yaml"
    if not path.exists():
        return None
    parts = {
        part.subject: part.text
        for seed in profile.sources.seed
        for part in shipped_parts(str(seed.url))
    }
    return StarterMaterial(profile, load_starter_kit(path), parts)


__all__ = ["STARTER_KITS_DIR", "load_starter_kit", "starter_material"]
