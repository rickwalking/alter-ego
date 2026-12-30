"""The two hands of the market poster: a brush for titles, a round bold for the rest."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    Look,
    Place,
    text_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.foot import (
    source_strip,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Face,
    SetText,
    Type,
)

BRUSH = Face("Knewave", 400, "knewave-400.json")
BOLD = Face("Baloo 2", 700, "baloo-2-700.json")
BRUSH_LEADING, BOLD_LEADING = 0.95, 1.16
"""The line heights of ``.brush`` and ``.bold`` in ``template.css``."""

SMALLEST_BRUSH = 66
"""Red on yellow and yellow on red can be read from this size on, and no smaller."""

MARGIN = 62
"""What stays free at the left and the right of a slide."""

SMALLEST_BOLD = 34
"""12 pixels on a phone, where a slide is 390 wide: no text to read is smaller."""

HIGH_TAG = 66
"""Where a label is stuck on a slide that starts with its photo, under the author."""

TAG_RISE = 40
"""How far a label reaches over the torn edge it is stuck on."""

_TILT = -3
_RISE = 0.0524
"""How far a line turned by ``_TILT`` climbs, for each pixel of its width."""

_ACCENT = 0.2
"""How far an accent on a capital reaches over its line, in type sizes."""


def brush(largest: int, smallest: int = SMALLEST_BRUSH) -> Type:
    """The brush, at the largest size that fits between these."""
    return Type(BRUSH, BRUSH_LEADING, largest, smallest)


def bold(largest: int, smallest: int = SMALLEST_BOLD) -> Type:
    """The round bold, at the largest size that fits between these."""
    return Type(BOLD, BOLD_LEADING, largest, smallest)


def head_room(size: int, width: float) -> float:
    """What a tilted title needs free above its box: its climb and its accents."""
    return width * _RISE + size * _ACCENT


def imprint(slide: FamilySlide) -> str:
    """The strip a printer signs a poster on, which here names the source."""
    return source_strip(slide, bold(SMALLEST_BOLD), MARGIN)


def title(text: str, laid: SetText, place: Place) -> str:
    """A brushed title climbing to the right; ``place`` says where, not how tall."""
    tilted = Place(place.left, place.top, place.width, laid.height, _TILT)
    return text_block(text, Look("h2", "brush title", laid.size), tilted)


def words(text: str, laid: SetText, place: Place) -> str:
    """A text in the round bold, straight."""
    straight = Place(place.left, place.top, place.width, laid.height)
    return text_block(text, Look("p", "bold words", laid.size), straight)


__all__ = [
    "BOLD",
    "BRUSH",
    "HIGH_TAG",
    "MARGIN",
    "SMALLEST_BOLD",
    "SMALLEST_BRUSH",
    "TAG_RISE",
    "bold",
    "brush",
    "head_room",
    "imprint",
    "title",
    "words",
]
