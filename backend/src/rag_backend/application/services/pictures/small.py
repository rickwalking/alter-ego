"""Small WebP copies of pictures, made when first asked for.

A copy lies under ``.small`` in the folder it is kept in, at the same path as its
picture, and carries the time of that picture: a copy with another time is made again.
There is one file per picture and width, so a remade picture never leaves copies behind.
"""

from __future__ import annotations

import os
import tempfile
import threading
from pathlib import Path

import structlog

from rag_backend.domain.constants.pictures import (
    SMALL_PICTURE_FORMAT,
    SMALL_PICTURE_QUALITY,
    SMALL_PICTURE_SUFFIX,
    SMALL_PICTURE_WIDTHS,
    SMALL_PICTURES_DIR,
)

logger = structlog.get_logger(__name__)

_LOG_NOT_MADE = "small_picture_not_made"
_PLAIN_MODES = frozenset({"RGB", "RGBA"})
_WITH_ALPHA = "RGBA"
_making = threading.Lock()
"""One copy at a time in a process: it is made once, and memory stays bounded."""


def small_picture(picture: Path, kept_in: Path, width: int) -> Path | None:
    """The copy of ``picture`` that is ``width`` wide, made now when it has to be.

    None when it cannot be made: the caller sends the picture itself.
    """
    place = _place(picture, kept_in, width)
    if place is None:
        return None
    try:
        if _is_current(place, picture):
            return place
        with _making:
            if not _is_current(place, picture):
                _make(picture, place, width)
    except (OSError, ValueError, SyntaxError) as error:
        logger.warning(_LOG_NOT_MADE, picture=picture.name, error=str(error))
        return None
    return place


def forget_small(picture: Path, kept_in: Path) -> None:
    """Remove the copies of a picture that is removed."""
    for width in SMALL_PICTURE_WIDTHS:
        place = _place(picture, kept_in, width)
        if place is not None:
            place.unlink(missing_ok=True)


def _place(picture: Path, kept_in: Path, width: int) -> Path | None:
    """Where the copy lies; None for another width or a picture outside the folder."""
    root = kept_in.resolve()
    found = picture.resolve()
    if width not in SMALL_PICTURE_WIDTHS or not found.is_relative_to(root):
        return None
    inside = found.relative_to(root)
    name = f"{inside.name}.{width}{SMALL_PICTURE_SUFFIX}"
    return root / SMALL_PICTURES_DIR / inside.with_name(name)


def _is_current(place: Path, picture: Path) -> bool:
    made_for = picture.stat().st_mtime_ns
    return place.is_file() and place.stat().st_mtime_ns == made_for


def _make(picture: Path, place: Path, width: int) -> None:
    """Write the copy beside its place first, so nobody reads half of one."""
    from PIL import Image

    place.parent.mkdir(parents=True, exist_ok=True)
    with picture.open("rb") as source:
        made_for = os.fstat(source.fileno()).st_mtime_ns
        with Image.open(source) as image:
            height = max(1, round(image.height * width / image.width))
            image.draft("RGB", (width, height))
            plain = image if image.mode in _PLAIN_MODES else image.convert(_WITH_ALPHA)
            plain.thumbnail((width, height))
            with tempfile.TemporaryDirectory(dir=place.parent) as writing:
                written = Path(writing) / place.name
                plain.save(written, SMALL_PICTURE_FORMAT, quality=SMALL_PICTURE_QUALITY)
                os.utime(written, ns=(made_for, made_for))
                written.replace(place)


__all__ = ["forget_small", "small_picture"]
