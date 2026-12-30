"""A small copy of a photo, and a print of it that tells the same photo again."""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from io import BytesIO

from PIL import Image

_SMALL = (264, 420)
_SMALL_QUALITY = 70
_MOST_PIXELS = 4_000_000
_SIDE = 16
_ALIKE = 12
"""Of 256 signs: how many differ between two sizes of one photo."""
_ENOUGH = 32
"""With fewer signs a photo is nearly empty, and two such photos look alike."""


@dataclass(frozen=True)
class SmallPhoto:
    """A small WebP file and its print."""

    content: bytes
    print: str


def small_photo(content: bytes) -> SmallPhoto | None:
    """A smaller copy without anything but the picture; None when it is not one."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as opened:
                if opened.width * opened.height > _MOST_PIXELS:
                    return None
                picture = opened.convert("RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombWarning):
        return None
    mark = _print_of(picture)
    picture.thumbnail(_SMALL)
    written = BytesIO()
    picture.save(written, "WEBP", quality=_SMALL_QUALITY)
    return SmallPhoto(written.getvalue(), mark)


def _print_of(picture: Image.Image) -> str:
    """Whether each part of the photo is lighter than the next one, as signs."""
    size = (_SIDE + 1, _SIDE)
    lights = picture.convert("L").resize(size, Image.Resampling.LANCZOS).tobytes()
    signs = 0
    for row in range(_SIDE):
        for column in range(_SIDE):
            at = row * (_SIDE + 1) + column
            signs = signs << 1 | (lights[at] > lights[at + 1])
    return f"{signs:0{_SIDE * _SIDE // 4}x}"


def are_one_photo(one: str, other: str) -> bool:
    """Whether two prints are of the same photo."""
    first, second = int(one, 16), int(other, 16)
    if min(first.bit_count(), second.bit_count()) < _ENOUGH:
        return first == second
    return (first ^ second).bit_count() <= _ALIKE


__all__ = ["SmallPhoto", "are_one_photo", "small_photo"]
