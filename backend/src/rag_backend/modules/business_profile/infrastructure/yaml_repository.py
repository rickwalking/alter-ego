"""Business profiles read from one YAML file per profile."""

from __future__ import annotations

from pathlib import Path
from typing import TypeVar

import yaml
from pydantic import BaseModel, ValidationError

from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.modules.business_profile.constants import (
    ERR_CREDENTIAL,
    ERR_KEY_MISMATCH,
    ERR_NOT_YAML,
    ERR_UNKNOWN_PROFILE,
)
from rag_backend.modules.business_profile.domain.errors import BusinessProfileError
from rag_backend.modules.business_profile.domain.models import BusinessProfile
from rag_backend.modules.business_profile.infrastructure.credentials import (
    credential_field,
)

DocumentT = TypeVar("DocumentT", bound=BaseModel)

PROFILES_DIR = Path(__file__).parent / "profiles"
_SUFFIX = ".yaml"
_FIELD_KEY = "key"
_FIELD_DOCUMENT = "document"


def _read(path: Path) -> dict[object, object]:
    try:
        document = yaml.safe_load(path.read_text(encoding=ENCODING_UTF8))
    except yaml.YAMLError as exc:
        raise BusinessProfileError(path.name, _FIELD_DOCUMENT, ERR_NOT_YAML) from exc
    if not isinstance(document, dict):
        raise BusinessProfileError(path.name, _FIELD_DOCUMENT, ERR_NOT_YAML)
    return document


def load_document(path: Path, model: type[DocumentT]) -> DocumentT:
    """Parse and validate one YAML file as ``model``.

    The error names the first bad field and never repeats its value, which could
    be a pasted secret.
    """
    document = _read(path)
    secret = credential_field(document)
    if secret is not None:
        raise BusinessProfileError(path.name, secret, ERR_CREDENTIAL)
    try:
        return model.model_validate(document)
    except ValidationError as exc:
        first = exc.errors(include_input=False, include_url=False)[0]
        field = ".".join(str(part) for part in first["loc"])
        raise BusinessProfileError(path.name, field, first["msg"]) from None


def load_profile(path: Path) -> BusinessProfile:
    """Parse and validate one profile file."""
    profile = load_document(path, BusinessProfile)
    if profile.key != path.stem:
        raise BusinessProfileError(path.name, _FIELD_KEY, ERR_KEY_MISMATCH)
    return profile


class YamlBusinessProfileRepository:
    """Profiles of ``directory``, each read once and kept."""

    def __init__(self, directory: Path = PROFILES_DIR) -> None:
        self._paths = {path.stem: path for path in directory.glob(f"*{_SUFFIX}")}
        self._loaded: dict[str, BusinessProfile] = {}

    def known_keys(self) -> tuple[str, ...]:
        """The known profile keys, sorted."""
        return tuple(sorted(self._paths))

    def get(self, key: str) -> BusinessProfile:
        """The validated profile; raises ``BusinessProfileError`` when unusable."""
        path = self._paths.get(key)
        if path is None:
            raise BusinessProfileError(key, _FIELD_KEY, ERR_UNKNOWN_PROFILE)
        if key not in self._loaded:
            self._loaded[key] = load_profile(path)
        return self._loaded[key]


__all__ = [
    "PROFILES_DIR",
    "YamlBusinessProfileRepository",
    "load_document",
    "load_profile",
]
