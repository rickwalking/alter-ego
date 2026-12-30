"""What a company created in the studio starts with: the same rubric for any subject."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from rag_backend.modules.business_profile.domain.models import StarterRubric
from rag_backend.modules.business_profile.domain.studio_keys import studio_row_name
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    load_document,
)

_RUBRIC = Path(__file__).parent / "studio_rubric.yaml"


@lru_cache(maxsize=1)
def _shipped() -> StarterRubric:
    return load_document(_RUBRIC, StarterRubric)


def studio_rubric(key: str) -> StarterRubric:
    """The rubric of the company ``key``, under a name of its own."""
    return _shipped().model_copy(update={"name": studio_row_name(key)})


__all__ = ["studio_rubric"]
