"""The two faces of the film: a tall gothic in capitals, and the subtitles."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    Look,
    Place,
    label_slot,
    line,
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
    Room,
    SetText,
    Type,
    fit,
)

GOTHIC = Face("League Gothic", 400, "league-gothic-400.json", capitals=True)
CABIN = Face("Cabin", 600, "cabin-600.json")
_GOTHIC_LEADING, _PLAIN_LEADING, _SPOKEN_LEADING = 1.0, 1.24, 1.32
"""The line heights of ``.gothic``, ``.plain`` and ``.spoken`` in ``template.css``."""

SMALLEST_GOTHIC = 66
"""Read over a photo from this size on."""

SMALLEST_PLAIN = 34
"""12 pixels on a phone, where a slide is 390 wide: no text to read is smaller."""

MARGIN = 64
TOP = 56
_SPOKEN_SIDES = 0.7
"""What the ground of a subtitle takes at both sides, in its type size.

Browsers differ in whether it counts where a line breaks, so both are allowed for: the
block leaves it free, and the text is fitted without it.
"""


def gothic(largest: int, smallest: int = SMALLEST_GOTHIC) -> Type:
    """The capitals, at the largest size that fits between these."""
    return Type(GOTHIC, _GOTHIC_LEADING, largest, smallest)


def plain(largest: int, smallest: int = SMALLEST_PLAIN) -> Type:
    """A text on black, at the largest size that fits between these."""
    return Type(CABIN, _PLAIN_LEADING, largest, smallest)


def fit_spoken(text: str, largest: int, room: Room) -> SetText:
    """A subtitle at its size; each of its lines stands on a ground of its own."""
    style = Type(CABIN, _SPOKEN_LEADING, largest, SMALLEST_PLAIN)
    return fit(text, style, Room(room.width - 2 * _SPOKEN_SIDES * largest, room.height))


def title(text: str, laid: SetText, place: Place) -> str:
    """A title; ``place`` says where, not how tall."""
    own = Place(place.left, place.top, place.width, laid.height)
    return text_block(text, Look("h2", "gothic title", laid.size), own)


def words(text: str, laid: SetText, place: Place) -> str:
    """A text on black; ``place`` says where, not how tall."""
    own = Place(place.left, place.top, place.width, laid.height)
    return text_block(text, Look("p", "plain words", laid.size), own)


def spoken(text: str, laid: SetText, place: Place) -> str:
    """A subtitle, which can be read over any photo."""
    if not text:
        return ""
    own = Place(place.left, place.top, place.width).css()
    return (
        f'<div class="subtitle" data-block data-room="{laid.height:.0f}" '
        f'style="{own};padding:0 {laid.size * _SPOKEN_SIDES / 2:.0f}px">'
        f"{line(text, Look('span', 'spoken', laid.size))}</div>"
    )


def tag(top: float) -> str:
    """Where a person's label goes: under the author of a photo."""
    return label_slot(0, top + 64)


def note(slide: FamilySlide) -> str:
    """The strip with the source of the slide."""
    return source_strip(slide, plain(SMALLEST_PLAIN), MARGIN)


__all__ = [
    "MARGIN",
    "SMALLEST_GOTHIC",
    "SMALLEST_PLAIN",
    "TOP",
    "fit_spoken",
    "gothic",
    "note",
    "plain",
    "spoken",
    "tag",
    "title",
    "words",
]
