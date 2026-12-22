"""The profile as it was when a carousel was created, with its content hash.

A carousel in progress reads this copy, so editing a profile file never changes
what an existing carousel says. The hash covers the stored JSON itself, so a row
edited by hand is refused instead of being published under a changed identity.
"""

from __future__ import annotations

import hashlib
import json

from pydantic import JsonValue, ValidationError

from rag_backend.modules.business_profile.constants import (
    ERR_SNAPSHOT_CHANGED,
    ERR_SNAPSHOT_KEY,
    ERR_SNAPSHOT_MISSING,
    ERR_SNAPSHOT_SHAPE,
    SNAPSHOT_HASH,
    SNAPSHOT_PROFILE,
)
from rag_backend.modules.business_profile.domain.errors import UnusableSnapshotError
from rag_backend.modules.business_profile.domain.models import BusinessProfile

ProfileSnapshot = dict[str, JsonValue]


def content_hash(profile: JsonValue) -> str:
    """SHA-256 of the profile's canonical JSON (key order does not matter)."""
    canonical = json.dumps(
        profile, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def freeze(profile: BusinessProfile) -> ProfileSnapshot:
    """The JSON stored on a new carousel."""
    data: JsonValue = profile.model_dump(mode="json")
    return {SNAPSHOT_HASH: content_hash(data), SNAPSHOT_PROFILE: data}


def thaw(key: str, snapshot: ProfileSnapshot | None) -> BusinessProfile:
    """The profile stored under ``key``; raises when it cannot be used."""
    if snapshot is None:
        raise UnusableSnapshotError(ERR_SNAPSHOT_MISSING)
    data = snapshot.get(SNAPSHOT_PROFILE)
    if snapshot.get(SNAPSHOT_HASH) != content_hash(data):
        raise UnusableSnapshotError(ERR_SNAPSHOT_CHANGED)
    try:
        profile = BusinessProfile.model_validate(data)
    except ValidationError as exc:
        raise UnusableSnapshotError(ERR_SNAPSHOT_SHAPE) from exc
    if profile.key != key:
        raise UnusableSnapshotError(ERR_SNAPSHOT_KEY)
    return profile


__all__ = ["ProfileSnapshot", "content_hash", "freeze", "thaw"]
