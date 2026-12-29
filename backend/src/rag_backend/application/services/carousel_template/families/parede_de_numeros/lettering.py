"""The two faces of the wall: a poster grotesque for figures, a plain one for texts."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    Look,
    Place,
    label_slot,
    text_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
    source_strip,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Face,
    SetText,
    Type,
)

DISPLAY = Face("Big Shoulders Display", 900, "big-shoulders-display-900.json")
PLAIN = Face("Familjen Grotesk", 600, "familjen-grotesk-600.json")
_DISPLAY_LEADING, _PLAIN_LEADING = 0.98, 1.18
"""The line heights of ``.figure`` and ``.plain`` in ``template.css``."""

SMALLEST_DISPLAY = 68
"""Orange on green can be read from this size on, and no smaller."""

SMALLEST_PLAIN = 34
"""12 pixels on a phone, where a slide is 390 wide: no text to read is smaller."""

_TAG = 64
"""The room of a label and what is around it."""

MARGIN = 56
TOP = 40
"""What stays free at the sides and over the title."""


def display(largest: int, smallest: int = SMALLEST_DISPLAY) -> Type:
    """The poster face, at the largest size that fits between these."""
    return Type(DISPLAY, _DISPLAY_LEADING, largest, smallest)


def plain(largest: int, smallest: int = SMALLEST_PLAIN) -> Type:
    """The text face, at the largest size that fits between these."""
    return Type(PLAIN, _PLAIN_LEADING, largest, smallest)


def title(text: str, laid: SetText, place: Place) -> str:
    """A title; ``place`` says where, not how tall."""
    own = Place(place.left, place.top, place.width, laid.height)
    return text_block(text, Look("h2", "figure title", laid.size), own)


def words(text: str, laid: SetText, place: Place) -> str:
    """A text in the plain face; ``place`` says where, not how tall."""
    own = Place(place.left, place.top, place.width, laid.height)
    return text_block(text, Look("p", "plain words", laid.size), own)


def tag(slide: FamilySlide, *, over_credit: bool = False) -> str:
    """Where a person's label goes: at the left foot, over the author of a photo."""
    rise = _TAG * (2 if over_credit else 1)
    return label_slot(MARGIN, floor_of(slide) - rise)


def note(slide: FamilySlide) -> str:
    """The note under a chart that says where its numbers are from."""
    return source_strip(slide, plain(SMALLEST_PLAIN), MARGIN)


__all__ = [
    "DISPLAY",
    "MARGIN",
    "PLAIN",
    "SMALLEST_DISPLAY",
    "SMALLEST_PLAIN",
    "TOP",
    "display",
    "note",
    "plain",
    "tag",
    "title",
    "words",
]
