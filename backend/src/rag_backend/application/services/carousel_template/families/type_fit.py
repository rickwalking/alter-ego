"""Type sizes that fit, from the measured widths of the fonts a family uses.

A family's fonts are loaded from Google Fonts when a slide is drawn, so there is no file
to measure here; ``scripts/measure_font_widths.py`` writes down how wide each letter is.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from rag_backend.application.services.carousel_template.helpers import (
    _plain_text_for_attribute,
)
from rag_backend.application.services.carousel_template.text_marks import (
    mark_factor,
    mark_width,
)
from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.domain.slide_fonts import FAMILIES, FamilyName

WIDTHS_DIR = Path(__file__).parent / "widths"
_UNITS = 1000
_WIDEST = "W"
_MARGIN = 0.985
"""A browser rounds letters its own way, so a little of each line stays free."""

_STEP = 2


@cache
def _widths(filename: str) -> Mapping[str, int]:
    found = json.loads((WIDTHS_DIR / filename).read_text(encoding=ENCODING_UTF8))
    return {str(letter): int(width) for letter, width in found.items()}


@dataclass(frozen=True)
class Face:
    """An offered font at one weight, and the file with its measured widths.

    With ``capitals`` the stylesheet of the family sets every letter as a capital, and
    ``spacing`` is what its ``letter-spacing`` adds to each one, in type sizes.
    """

    family: FamilyName
    weight: int
    widths: str
    capitals: bool = False
    spacing: float = 0

    def width(self, text: str) -> float:
        """The width of ``text`` on one line, in type sizes."""
        known = _widths(self.widths)
        drawn = text.upper() if self.capitals else text
        letters = sum(known.get(each, known[_WIDEST]) for each in drawn)
        return letters / _UNITS + self.spacing * len(drawn)


@dataclass(frozen=True)
class Type:
    """How a text is set: its face, line height and the sizes it may have.

    One that does not ``wrap`` stays on one line, as a number with its unit does.
    """

    face: Face
    leading: float
    largest: int
    smallest: int
    wrap: bool = True


@dataclass(frozen=True)
class Room:
    """The space a text may take."""

    width: float
    height: float


@dataclass(frozen=True)
class SetText:
    """A text at its size: the lines it wraps to and the space they take."""

    size: int
    lines: int
    height: float
    fits: bool = True


def _widened(text: str, face: Face) -> float:
    """How much wider the letters are for a font a person chose for ``text``."""
    own = mark_width(text)
    return own / FAMILIES[face.family].width if own != 1 else 1.0


def line_width(text: str, face: Face, size: int) -> float:
    """How wide ``text``, with its marks, is on one line."""
    return face.width(_plain_text_for_attribute(text)) * size * _widened(text, face)


def _lines(words: list[float], space: float, width: float) -> int:
    """How many lines words of these widths wrap to."""
    lines, current = 1, 0.0
    for word in words:
        after = current + space + word if current else word
        if current and after > width:
            lines, current = lines + 1, word
        else:
            current = after
    return lines


def _set(text: str, size: int, place: tuple[Type, Room]) -> SetText:
    """``text``, with its marks, at ``size``.

    A line just as wide as its room may break or not, as the browser likes. The height
    counts the break, and only the smallest size is taken like that.
    """
    style, room = place
    face = style.face
    wider = _widened(text, face)
    plain = _plain_text_for_attribute(text)
    words = [
        face.width(word) * size * wider
        for word in (plain.split() if style.wrap else filter(None, [plain]))
    ]
    width = room.width * _MARGIN
    lines = _lines(words, face.width(" ") * size * wider, width) if words else 0
    height = lines * size * style.leading
    is_sure = not words or lines == _lines(
        words, face.width(" ") * size * wider, room.width
    )
    may_be = is_sure or size <= style.smallest
    fits = may_be and max(words, default=0) <= width and height <= room.height
    return SetText(size, lines, height, fits)


def fit(text: str, style: Type, room: Room) -> SetText:
    """``text`` at the largest size that fits, or at the smallest one.

    A person can ask for a text larger or smaller than that: it is, as far as it fits.
    """
    size = style.largest
    fitted = _set(text, size, (style, room))
    while not fitted.fits and size > style.smallest:
        size = max(style.smallest, size - _STEP)
        fitted = _set(text, size, (style, room))
    factor = mark_factor(text)
    if factor == 1:
        return fitted
    asked = round(size * factor)
    while asked > size and not _set(text, asked, (style, room)).fits:
        asked -= 1
    return _set(text, asked, (style, room))


def fit_in_one_of(text: str, style: Type, rooms: Sequence[Room]) -> SetText:
    """``text`` in the first of ``rooms`` that holds it, or in the last one."""
    for room in rooms:
        laid = fit(text, style, room)
        if laid.fits:
            break
    return laid


__all__ = [
    "WIDTHS_DIR",
    "Face",
    "Room",
    "SetText",
    "Type",
    "fit",
    "fit_in_one_of",
    "line_width",
]
