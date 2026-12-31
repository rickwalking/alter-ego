"""The parts of a shop front: sign, opening, shutter, awning, boards and plates."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    FamilySlide,
    Look,
    Place,
    Room,
    drawing,
    fit,
    picture_block,
    signed_line,
)

from .lettering import SMALLEST, Line, headline, painted, plain
from .street import FOOT, house_of

LEFT, RIGHT = 58, 1020
SIGN_TOP = 82
SIGN_PAD, _SIGN_SIDE = 32, 52
_UNDER_TITLE = 14
_MOST_CENTRED = 6
"""A text of more lines than this begins them all at the left."""
OPENING_GAP = 48
"""What is seen of the wall between a sign and the opening under it."""

SMALLEST_TITLE = 52
_CROOKED = ((8, 0, 9, 9), (5, 0, 8, 10), (0, 7, 5, 8), (6, 2, 0, 9), (2, 8, 9, 3))
_STRAIGHTER = 170
"""A board lower than this is less crooked, or its edge would touch the words."""

_SLAT = 60


@dataclass(frozen=True)
class Box:
    """A part of the front, straight; it is drawn a little crooked."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top

    def inside(self, by: float) -> Box:
        """The box without an edge ``by`` wide."""
        return Box(
            self.left + by, self.top + by, self.right - by, self.bottom - by * 0.7
        )

    def path(self, turn: int = 0) -> str:
        """Four corners, none of them quite right."""
        share = min(1.0, self.height / _STRAIGHTER)
        corners = _CROOKED[turn % len(_CROOKED)]
        one, two, three, four = (each * share for each in corners)
        return (
            f"M{self.left:.0f} {self.top + one:.0f}"
            f"L{self.right:.0f} {self.top + two:.0f}"
            f"L{self.right - three:.0f} {self.bottom - two:.0f}"
            f"L{self.left + four:.0f} {self.bottom:.0f}Z"
        )


def inked(texts: str, ground: str) -> str:
    """``texts`` in the ink that is read on ``ground``, a colour by its name."""
    return f'<div class="ink" style="--ink:var(--on_{ground})">{texts}</div>'


def panel(box: Box, colors: str, turn: int = 0) -> str:
    """A flat board; ``colors`` are the classes of its ground and its edge."""
    return f'<path class="{colors}" d="{box.path(turn)}"/>'


@dataclass(frozen=True)
class Sign:
    """The sign over a shop: the heading, and under it a text if there is one."""

    slide: FamilySlide
    title: Line
    body: Line

    @property
    def box(self) -> Box:
        under = self.body.height + (_UNDER_TITLE if self.body.height else 0)
        tall = self.title.height + under + 2 * SIGN_PAD
        return Box(LEFT, SIGN_TOP, RIGHT, SIGN_TOP + (tall if self.is_shown else 0))

    @property
    def is_shown(self) -> bool:
        return bool(self.title.text or self.body.text)

    @property
    def end(self) -> float:
        """Where the wall under the sign begins."""
        return self.box.bottom

    @property
    def fits(self) -> bool:
        return self.title.laid.fits and self.body.laid.fits

    def shapes(self) -> str:
        """The board of the sign."""
        house = house_of(self.slide.number, self.slide.total)
        colors = f"{house.sign} edge-{house.edge}"
        return panel(self.box, colors, self.slide.number) if self.is_shown else ""

    def texts(self) -> str:
        """The words on the board, in the ink of its colour."""
        house = house_of(self.slide.number, self.slide.total)
        left, wide = LEFT + _SIGN_SIDE, RIGHT - LEFT - 2 * _SIGN_SIDE
        top = SIGN_TOP + SIGN_PAD
        under = top + self.title.height + _UNDER_TITLE * bool(self.title.height)
        words = self.title.at(left, top, wide) + self.body.at(left, under, wide)
        return inked(words, house.sign)


def sign_over(slide: FamilySlide, room: Room, *, reading: int = 0) -> Sign:
    """The sign of ``slide``: ``room`` is what its title and its text may be high.

    ``reading`` is the largest size of the text; without it the sign has a title only.
    """
    wide = RIGHT - LEFT - 2 * _SIGN_SIDE
    title = headline(
        slide.heading, painted(128, SMALLEST_TITLE), Room(wide, room.width)
    )
    text = slide.body if reading else ""
    body = headline(text, plain(reading or SMALLEST), Room(wide, room.height))
    name = "plain words" if body.lines > _MOST_CENTRED else "plain words middle"
    return Sign(
        slide,
        Line(slide.heading, Look("h2", "sign title", title.size), title),
        Line(text, Look("p", name, body.size), body),
    )


def opening(slide: FamilySlide, top: float, ground: str) -> str:
    """The door or window of the shop from ``top`` to the pavement."""
    house = house_of(slide.number, slide.total)
    edge = "sun" if house.wall == "deep" else "line"
    box = Box(54, top, 1026, FOOT + 10)
    return panel(box, f"night edge-{edge}", slide.number + 1) + panel(
        inner(top), ground, slide.number + 1
    )


def inner(top: float) -> Box:
    """The glass in an opening that begins at ``top``."""
    return Box(78, top + 24, 1002, FOOT)


def slats(box: Box, step: float = _SLAT) -> str:
    """The lines of a steel shutter."""
    rows = int(box.height // step)
    path = "".join(
        f"M{box.left:.0f} {box.top + step * at:.0f}L{box.right:.0f} "
        f"{box.top + step * at - 7:.0f}"
        for at in range(1, rows + 1)
    )
    return f'<path class="slats" d="{path}"/>'


def rolled(slide: FamilySlide, top: float) -> tuple[str, float]:
    """What still hangs down of the shutter, less on every slide, and where it ends."""
    left = 1 - (slide.number - 1) / max(1, slide.total - 1)
    tall = round(left * 4) * 22
    if not tall:
        return "", top + 24
    box = Box(78, top + 22, 1002, top + 22 + tall)
    bar = Box(74, box.bottom - 6, 1006, box.bottom + 10)
    return (
        panel(box, "pale") + slats(box, 22) + panel(bar, "line"),
        bar.bottom,
    )


def awning(top: float, tall: float = 100) -> str:
    """Striped cloth over the whole front, with a scalloped edge."""
    left, right, count = 22, 1058, 10
    wide = (right - left) / count
    low = top + tall * 0.7
    stripes = "".join(
        f"M{left + 34 + (wide - 6.8) * at:.0f} {top:.0f}h{wide - 6.8:.0f}"
        f"L{left + wide * (at + 1):.0f} {low:.0f}h-{wide:.0f}Z"
        for at in range(1, count, 2)
    )
    scallops = "".join(
        f"q{wide / 2:.1f} {tall * 0.42:.0f} {wide:.1f} 0" for _ in range(count)
    )
    return (
        f'<path class="sun edge-line thin" d="M{left + 34} {top:.0f}H{right - 34}'
        f'L{right} {low:.0f}H{left}Z"/><path class="paper" d="{stripes}"/>'
        f'<path class="sun edge-line thin" d="M{left} {low:.0f}{scallops}V{low - 8:.0f}'
        f'H{left}Z"/>'
    )


def door_plate(word: str, place: Place) -> str:
    """The small board that says that a shop is closed or open, on its cord."""
    left, top, wide = place.left, place.top, place.width
    size = fit(word, painted(80, 34), Room(wide - 44, 90)).size
    tall = size * 1.06 + 34
    box = Box(left, top, left + wide, top + tall)
    middle = left + wide / 2
    cord = (
        f'<path class="cord" d="M{left + 30:.0f} {top + 8:.0f}L{middle:.0f} '
        f'{top - 46:.0f}L{left + wide - 30:.0f} {top + 6:.0f}"/>'
        f'<circle class="line" cx="{middle:.0f}" cy="{top - 48:.0f}" r="9"/>'
    )
    text = signed_line(
        word,
        Look("div", "sign plate-word", size),
        Place(left + 16, top + 18, wide - 32, size * 1.06),
    )
    return drawing(cord + panel(box, "deep edge-paper thin", 1)) + text


def over(inner_shapes: str) -> str:
    """Shapes that lie on a photo and let a person reach it."""
    return f'<div class="over">{drawing(inner_shapes)}</div>'


def photo(slide: FamilySlide, top: float, end: float) -> str:
    """The picture of the slide in the shop window down to ``end``, behind its bars."""
    glass = replace(inner(top), bottom=end)
    place = Place(glass.left, glass.top, glass.width, glass.height)
    frame = Box(66, top + 12, 1014, FOOT + 8)
    bars = f"M540 {glass.top:.0f}V{end:.0f}"
    return picture_block(slide.picture, place) + over(
        f'<path class="bar" d="{bars}"/><path class="hole" d="{frame.path(2)}"/>'
    )


__all__ = [
    "LEFT",
    "OPENING_GAP",
    "RIGHT",
    "SIGN_TOP",
    "Box",
    "Sign",
    "awning",
    "door_plate",
    "inked",
    "inner",
    "opening",
    "over",
    "panel",
    "photo",
    "rolled",
    "sign_over",
    "slats",
]
