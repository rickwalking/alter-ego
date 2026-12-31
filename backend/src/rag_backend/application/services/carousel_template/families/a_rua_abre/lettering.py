"""The three faces of the street: sign painter, plain reading and handwriting."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    NOBODY,
    Face,
    FamilySlide,
    Look,
    Place,
    Room,
    SetText,
    Type,
    fit,
    label_slot,
    line_width,
    signed_line,
    source_strip,
    text_block,
)
from rag_backend.application.services.carousel_template.identity import handle_with_at
from rag_backend.domain.constants import LANGUAGE_EN

PAINTED = Face("Lilita One", 400, "lilita-one-400.json")
PLAIN = Face("Barlow", 700, "barlow-700.json")
"""Its regular letters are a little narrower, so a text measured as bold always fits."""

WRITTEN = Face("Gochi Hand", 400, "gochi-hand-400.json")

_PAINTED_LEADING, _PLAIN_LEADING, _WRITTEN_LEADING = 1.06, 1.22, 1.0
"""The line heights of ``.sign``, ``.plain`` and ``.hand`` in ``template.css``."""

SMALLEST = 34
"""12 pixels on a phone, where a slide is 390 wide: no text to read is smaller."""

MARGIN = 70
_HANDLE_TOP, _HANDLE_WIDTH = 1234, 460
_CLOSER = 0.9
_READ = "plain words"

CLOSED, OPEN = "closed", "open"
_PLATES = {CLOSED: ("FECHADO", "CLOSED"), OPEN: ("ABERTO", "OPEN")}


def plate_word(state: str, language: str) -> str:
    """The only words the street has of its own: that a shop is closed or open."""
    return _PLATES[state][language == LANGUAGE_EN]


def painted(largest: int, smallest: int = SMALLEST) -> Type:
    """The letters of the signs, at the largest size that fits between these."""
    return Type(PAINTED, _PAINTED_LEADING, largest, smallest)


def plain(largest: int, smallest: int = SMALLEST) -> Type:
    """The reading letters, at the largest size that fits between these."""
    return Type(PLAIN, _PLAIN_LEADING, largest, smallest)


def written(largest: int, smallest: int = 40) -> Type:
    """The handwriting, at the largest size that fits between these."""
    return Type(WRITTEN, _WRITTEN_LEADING, largest, smallest)


def headline(text: str, style: Type, room: Room) -> SetText:
    """``text`` as large as it fits, a little smaller where that saves a line."""
    laid = fit(text, style, room)
    size = max(style.smallest, round(laid.size * _CLOSER))
    closer = fit(text, replace(style, largest=size), room)
    return closer if closer.fits and closer.lines < laid.lines else laid


@dataclass(frozen=True)
class Line:
    """A text with its class and its size, which can be put anywhere."""

    text: str
    look: Look
    laid: SetText

    @property
    def height(self) -> float:
        return self.laid.height

    def centred(self) -> Line:
        """The same text with every line in the middle."""
        look = replace(self.look, name=f"{self.look.name} middle")
        return replace(self, look=look)

    def at(self, left: float, top: float, width: float) -> str:
        """The block of the text; nothing for an empty one."""
        return text_block(self.text, self.look, Place(left, top, width, self.height))


def body_line(text: str, style: Type, room: Room) -> Line:
    """A text to read, as large as ``room`` allows."""
    laid = fit(text, style, room)
    return Line(text, Look("p", _READ, laid.size), laid)


def _whose(slide: FamilySlide) -> tuple[str, SetText]:
    """The account or the name of who signs, as the pavement shows it."""
    identity = slide.identity or NOBODY
    text = handle_with_at(identity.handle) or identity.name
    return text, fit(text, plain(SMALLEST, 24), Room(_HANDLE_WIDTH, 48))


def ground_free(slide: FamilySlide) -> float:
    """Where the pavement is free of words, from there to the right edge."""
    text, laid = _whose(slide)
    return MARGIN + 40 + line_width(text, PLAIN, laid.size) if text else MARGIN


def on_the_ground(slide: FamilySlide) -> str:
    """Whose street it is and the source, on the pavement, and the place of a label."""
    text, laid = _whose(slide)
    place = Place(MARGIN, _HANDLE_TOP, _HANDLE_WIDTH, laid.height)
    signed = signed_line(text, Look("div", "plain whose", laid.size), place)
    return (
        label_slot(MARGIN, 12)
        + source_strip(slide, plain(SMALLEST), MARGIN)
        + (signed if text and laid.fits else "")
    )


__all__ = [
    "CLOSED",
    "MARGIN",
    "OPEN",
    "SMALLEST",
    "Line",
    "body_line",
    "ground_free",
    "headline",
    "on_the_ground",
    "painted",
    "plain",
    "plate_word",
    "written",
]
