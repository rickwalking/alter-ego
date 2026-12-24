"""Which library photos an automatic cover takes: the least recently used."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from uuid import UUID

from rag_backend.domain.constants.cover_generation import COVER_GENERATION_MAX_PHOTOS


def rotate_photos(
    library: Sequence[UUID], last_used: Mapping[UUID, datetime]
) -> tuple[UUID, ...]:
    """Up to three photos: the never used ones first, then the oldest use.

    Ties keep the library's order (newest first), so every photo goes out
    before one goes twice.
    """
    unused = [photo for photo in library if photo not in last_used]
    used = sorted(
        (photo for photo in library if photo in last_used), key=last_used.__getitem__
    )
    return tuple([*unused, *used][:COVER_GENERATION_MAX_PHOTOS])


__all__ = ["rotate_photos"]
