"""The slide of numbers: each one on a plate, as houses carry theirs beside the door."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    NO_CREDIT,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Point,
    Room,
    SetText,
    drawing,
    first_that_fits,
    fit,
    line,
)

from .facade import UNDER_EAVES, low_windows, wall
from .lettering import MARGIN, WIDTH, Column, lay, plain, serif, signs
from .photos import Shown, window
from .valley import FOOT, View

_PLATE, _GUTTER = 456, 38
_LABEL = WIDTH - _PLATE - _GUTTER
_BORDER = 26
_BETWEEN = 20
_LINED, _LETTER_BOX = 130, 1.24
"""How high a plate is that has room for a line inside its edge, and how much
higher than its type size a letter's box is."""

_LARGEST_ROW, _LEAST_ROW = 292, 96
_PHOTO, _PHOTO_ROOM = 250, 360
_CROOKED = ((6, 0, 0, 5), (0, 7, 5, 0), (4, 2, 0, 6), (0, 4, 6, 1))


@dataclass(frozen=True)
class _Row:
    """A number at its size, with what it counts."""

    point: Point
    value: SetText
    label: SetText
    detail: SetText

    @property
    def fits(self) -> bool:
        return self.value.fits and self.label.fits and self.detail.fits

    def drawn(self, tall: float) -> str:
        """The number on its plate and the words beside it."""
        return (
            f'<div class="stat-card" style="height:{tall:.0f}px"><div class="plate">'
            f"{line(self.point.title, Look('div', 'serif value', self.value.size))}"
            f'</div><div class="said">'
            f"{line(self.point.body, Look('div', 'plain label', self.label.size))}"
            f"{line(self.point.detail, Look('div', 'plain', self.detail.size))}"
            "</div></div>"
        )


def _row(point: Point, size: int, tall: float) -> _Row:
    room = Room(_PLATE - 2 * _BORDER - 20, tall - 12)
    said = Room(_LABEL, tall * (0.6 if point.detail else 1))
    return _Row(
        point,
        fit(point.title, replace(serif(size, 44), wrap=False), room),
        fit(point.body, plain(46), said),
        fit(point.detail, plain(36), Room(_LABEL, tall * 0.4)),
    )


def _rows(points: Sequence[Point], tall: float) -> list[_Row]:
    """All numbers at the size that the widest of them allows."""
    is_lined = tall >= _LINED
    largest = round(min(168, tall * 0.8 if is_lined else (tall - 22) / _LETTER_BOX))
    found = [_row(point, largest, tall) for point in points]
    least = min((row.value.size for row in found), default=largest)
    return [_row(point, least, tall) for point in points]


def _plate(top: float, tall: float, at: int) -> str:
    """An enamel plate, not quite straight; a high one has a line inside its edge."""
    one, two, three, four = _CROOKED[at % len(_CROOKED)]
    left, right, end = MARGIN, MARGIN + _PLATE, top + tall
    outer = (
        f"M{left + four:.0f} {top + one:.0f}L{right - two:.0f} {top + two:.0f}"
        f"L{right - one:.0f} {end - three:.0f}L{left + three:.0f} {end - four:.0f}Z"
    )
    enamel = f'<path class="c o" d="{outer}"/>'
    if tall < _LINED:
        return f'<g class="sc">{enamel}</g>'
    by = 17
    inner = (
        f"M{left + by + four:.0f} {top + by + one:.0f}"
        f"L{right - by - two:.0f} {top + by + two:.0f}"
        f"L{right - by - one:.0f} {end - by - three:.0f}"
        f"L{left + by + three:.0f} {end - by - four:.0f}Z"
    )
    return f'<g class="sc">{enamel}<path class="ld" stroke-width="5" d="{inner}"/></g>'


@dataclass(frozen=True)
class _Wall:
    """The plates one under the other from ``top``, ``pitch`` apart."""

    slide: FamilySlide
    top: float
    pitch: float

    @property
    def tall(self) -> float:
        return self.pitch - _BETWEEN

    @property
    def end(self) -> float:
        return self.top + self.pitch * len(self.slide.points)

    @property
    def rows(self) -> list[_Row]:
        return _rows(self.slide.points, self.tall)

    @property
    def fits(self) -> bool:
        return all(row.fits for row in self.rows) and self.pitch >= _LEAST_ROW - 4

    def plates(self) -> str:
        return "".join(
            _plate(self.top + at * self.pitch, self.tall, at)
            for at in range(len(self.slide.points))
        )

    def texts(self) -> str:
        place = Place(MARGIN, self.top, SLIDE_WIDTH - 2 * MARGIN)
        return (
            f'<div class="plates" data-block data-room="{self.end - self.top:.0f}" '
            f'style="{place.css()}">'
            + "".join(row.drawn(self.tall) for row in self.rows)
            + "</div>"
        )


def _plates(slide: FamilySlide, photo: float) -> DrawnSlide:
    """The wall with its plates over ``photo`` pixels for a picture."""
    count = max(1, len(slide.points))
    low = FOOT - 24 - photo
    words = lay(slide, Column(UNDER_EAVES, low - count * _LEAST_ROW, WIDTH, 80, 270))
    top = words.end + 34
    held = _Wall(slide, top, min((low - top) / count, _LARGEST_ROW))
    shown, windows = Shown("", "", "", dict(NO_CREDIT)), ""
    if photo and slide.picture:
        high = FOOT - 80 - held.end
        shown = window(slide, Place(MARGIN + 84, held.end + 26, WIDTH - 168, high))
    else:
        windows = low_windows(held.end + 50, FOOT - 40, View(slide, 0, "").lights)
    markup = (
        drawing(wall("sun") + held.plates() + windows)
        + shown.photo
        + shown.over
        + words.drawn()
        + held.texts()
        + signs(slide)
    )
    ink = {"--ink": "var(--on-sun)", "--whose": "var(--paper)"}
    fits = words.fits and held.fits
    return DrawnSlide(markup, "numeros-da-casa", ink | shown.credit, fits)


def draw_numbers(slide: FamilySlide) -> DrawnSlide:
    """The numbers, over the photo in a window where there is one."""
    rooms = (_PHOTO_ROOM, _PHOTO, 0) if slide.picture else (0,)
    ways = [lambda own, room=room: _plates(own, room) for room in rooms]
    return first_that_fits(slide, ways)


__all__ = ["draw_numbers"]
