"""The two faces of the valley: a fat old-style serif, and a plain one to read."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    NOBODY,
    SLIDE_WIDTH,
    Face,
    FamilySlide,
    Look,
    Place,
    Room,
    SetText,
    Type,
    fit,
    label_slot,
    signed_line,
    source_strip,
    text_block,
)
from rag_backend.application.services.carousel_template.identity import handle_with_at

SERIF = Face("Fraunces", 800, "fraunces-800.json")
PLAIN = Face("Atkinson Hyperlegible", 700, "atkinson-hyperlegible-700.json")
"""Its regular letters are a little narrower, so a text measured as bold always fits."""

_SERIF_LEADING, _PLAIN_LEADING = 1.05, 1.18
"""The line heights of ``.serif`` and ``.plain`` in ``template.css``."""

SMALLEST_SERIF = 52
SMALLEST_PLAIN = 34
"""12 pixels on a phone, where a slide is 390 wide: no text to read is smaller."""

MARGIN = 70
WIDTH = SLIDE_WIDTH - 2 * MARGIN
TOP = 134
_HANDLE_TOP, _HANDLE_LEFT, _HANDLE = 64, 540, 34
_GAP = 22
_CLOSER = 0.91


def serif(largest: int, smallest: int = SMALLEST_SERIF) -> Type:
    """The headline letters, at the largest size that fits between these."""
    return Type(SERIF, _SERIF_LEADING, largest, smallest)


def plain(largest: int, smallest: int = SMALLEST_PLAIN) -> Type:
    """The reading letters, at the largest size that fits between these."""
    return Type(PLAIN, _PLAIN_LEADING, largest, smallest)


@dataclass(frozen=True)
class Column:
    """The place for the texts of a slide, and how large its headline may be."""

    top: float = TOP
    bottom: float = 800
    width: float = WIDTH
    largest: int = 88
    tallest: float = 380


@dataclass(frozen=True)
class Words:
    """A headline with the texts under it, laid in a column."""

    slide: FamilySlide
    column: Column
    title: SetText
    body: SetText
    extra: SetText

    @property
    def under(self) -> float:
        """Where the text begins."""
        gap = _GAP if self.title.lines else 0
        return self.column.top + self.title.height + gap

    @property
    def last(self) -> float:
        """Where the third text begins."""
        return self.under + self.body.height + (_GAP if self.extra.lines else 0)

    @property
    def end(self) -> float:
        """Where the drawing may begin."""
        return self.last + self.extra.height

    @property
    def fits(self) -> bool:
        """Whether all of it fits the column."""
        laid = self.title.fits and self.body.fits and self.extra.fits
        return laid and self.end <= self.column.bottom

    def drawn(self) -> str:
        """The texts, one under the other."""
        wide = self.column.width
        return (
            text_block(
                self.slide.heading,
                Look("h2", "serif title", self.title.size),
                Place(MARGIN, self.column.top, wide, self.title.height),
            )
            + text_block(
                self.slide.body,
                Look("p", "plain words", self.body.size),
                Place(MARGIN, self.under, wide, self.body.height),
            )
            + text_block(
                self.slide.extra,
                Look("p", "plain extra", self.extra.size),
                Place(MARGIN, self.last, wide, self.extra.height),
            )
        )


def headline(text: str, largest: int, room: Room) -> SetText:
    """``text`` as large as it fits, a little smaller where that saves a line."""
    laid = fit(text, serif(largest), room)
    closer = fit(text, serif(max(SMALLEST_SERIF, round(laid.size * _CLOSER))), room)
    return closer if closer.fits and closer.lines < laid.lines else laid


def lay(slide: FamilySlide, column: Column) -> Words:
    """The texts of ``slide`` in ``column``; a long one makes the headline smaller."""
    words = _laid(slide, column)
    for largest in range(column.largest - 8, SMALLEST_SERIF - 1, -8):
        if words.fits:
            break
        words = _laid(slide, replace(column, largest=largest))
    return words


def _laid(slide: FamilySlide, column: Column) -> Words:
    laid = headline(slide.heading, column.largest, Room(column.width, column.tallest))
    left = column.bottom - column.top - laid.height - _GAP
    extra = fit(slide.extra, plain(38), Room(column.width, left / 2))
    room = left - (extra.height + _GAP if extra.lines else 0)
    body = fit(slide.body, plain(42), Room(column.width, room))
    return Words(slide, column, laid, body, extra)


def signs(slide: FamilySlide) -> str:
    """What stands on every slide: whose it is, the place of a label, the source."""
    identity = slide.identity or NOBODY
    text = handle_with_at(identity.handle) or identity.name
    room = Room(SLIDE_WIDTH - _HANDLE_LEFT - MARGIN, 48)
    laid = fit(text, plain(_HANDLE, 24), room)
    place = Place(_HANDLE_LEFT, _HANDLE_TOP, room.width, laid.height)
    signed = signed_line(text, Look("div", "plain whose", laid.size), place)
    return (
        (signed if text and laid.fits else "")
        + label_slot(MARGIN, 48)
        + source_strip(slide, plain(SMALLEST_PLAIN), MARGIN)
    )


__all__ = [
    "MARGIN",
    "SMALLEST_PLAIN",
    "SMALLEST_SERIF",
    "TOP",
    "WIDTH",
    "Column",
    "Words",
    "headline",
    "lay",
    "plain",
    "serif",
    "signs",
]
