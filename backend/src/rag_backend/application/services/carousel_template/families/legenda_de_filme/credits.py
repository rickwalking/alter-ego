"""A list as the credits at the end of a film, under a strip of the photo."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    NO_CREDIT,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Place,
    Point,
    Room,
    credit_place,
    fit,
    floor_of,
    label_slot,
)

from .film import frame
from .lettering import MARGIN, SMALLEST_PLAIN, gothic, note, plain
from .listing import Line, lay_head

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_NAMES, _GUTTER = 430, 34
"""The column of the names and what is between both, as ``template.css`` has them."""

_STEPS, _FOOT = 20, 60
_LARGEST, _SMALLEST = (120, 54), (52, SMALLEST_PLAIN)
_LEAST_GAP, _LARGEST_GAP = 22, 74


@dataclass(frozen=True)
class _Style:
    """How tall the strip of the photo is, and whether a name stands over its text.

    ``slack`` is how far the points may be over their room.
    """

    strip: int
    is_stacked: bool = False
    slack: float = 0

    def line(self, point: Point, part: float) -> Line:
        """A point at ``part`` of the way from the largest sizes to the smallest."""
        name, said = (
            round(most - (most - least) * part)
            for most, least in zip(_LARGEST, _SMALLEST, strict=True)
        )
        names = _WIDTH if self.is_stacked else _NAMES
        says = _WIDTH if self.is_stacked else _WIDTH - _NAMES - _GUTTER
        return Line(
            point,
            fit(point.title, gothic(name, name), Room(names, _ENDLESS)),
            fit(point.body, plain(said, said), Room(says, _ENDLESS)),
        )

    def height(self, line: Line) -> float:
        """What a point takes."""
        return line.stacked if self.is_stacked else line.beside


_ENDLESS = 10_000.0


@dataclass(frozen=True)
class _Credits:
    """The points at their sizes, and what is free under each."""

    style: _Style
    lines: tuple[Line, ...]
    gap: float

    @property
    def height(self) -> float:
        return sum(self.style.height(each) + self.gap for each in self.lines)

    def drawn(self, top: float) -> str:
        """The points, from ``top`` down."""
        name = "points credits stacked" if self.style.is_stacked else "points credits"
        return (
            f'<div class="{name}" data-block data-room="{self.height:.0f}" '
            f'style="{Place(MARGIN, top, _WIDTH).css()}">'
            + "".join(
                each.drawn(self.style.height(each) + self.gap) for each in self.lines
            )
            + "</div>"
        )


def _laid(slide: FamilySlide, style: _Style, room: float) -> _Credits:
    """The points at the largest sizes that fit ``room``, or at the smallest ones."""
    for step in range(_STEPS + 1):
        lines = tuple(style.line(each, step / _STEPS) for each in slide.points)
        found = _Credits(style, lines, _LEAST_GAP)
        if found.height <= room and all(each.fits for each in lines):
            break
    spare = (room - found.height) / max(1, len(lines))
    return replace(found, gap=min(_LARGEST_GAP, _LEAST_GAP + max(0, spare)))


def _credits(style: _Style, slide: FamilySlide) -> DrawnSlide:
    """The points as names and what they stand for."""
    own = slide if style.strip else replace(slide, picture=None)
    strip = style.strip if own.picture else 0
    least = _laid(own, style, 0).height
    head = lay_head(own, strip + 44, _FOOT + least)
    room = floor_of(own) - head.end - _FOOT
    points = _laid(own, style, room)
    top = head.end + max(0, (room - points.height) / 2)
    markup = (
        (frame(own.picture, Place(0, 0, SLIDE_WIDTH, strip)) if strip else "")
        + head.drawn(own)
        + points.drawn(top)
        + label_slot(0, 64 if strip else 0)
        + note(own)
    )
    is_in = points.height <= room + style.slack
    fits = head.fits and is_in and all(each.fits for each in points.lines)
    credit = credit_place(0, 0, 620) if strip else dict(NO_CREDIT)
    return DrawnSlide(markup, "creditos", credit, fits)


_ROUNDING = 0.5
"""The gaps share out the free room, and their sum can be a hair over it."""

_STYLES = (
    _Style(330),
    _Style(200),
    _Style(200, is_stacked=True),
    _Style(0),
    _Style(0, is_stacked=True),
)
CREDITS = tuple(
    partial(_credits, style)
    for style in (*_STYLES, *(replace(each, slack=_ROUNDING) for each in _STYLES))
)
"""The ways to draw a list like this, from the largest photo to none.

They are tried without the rounding first, so that a carousel made before it was allowed
for keeps the one it has.
"""

__all__ = ["CREDITS"]
