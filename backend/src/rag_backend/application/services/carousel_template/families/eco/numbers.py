"""The slide of numbers: figures as tall as their rows, on the hill."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    DrawnSlide,
    FamilySlide,
    Look,
    NumberRow,
    Place,
    Point,
    Room,
    first_that_fits,
    fit,
    line,
    line_width,
)

from .head import Share, lay_sky
from .lettering import MARGIN, SMALLEST_TALL, TALL, WIDTH, note, plain, tag, tall
from .marks import marks_of
from .ridge import Gap, level_ridge
from .scene import arch, foot_of, seen_through

_WIDEST, _GUTTER, _WIDEST_SHAPE = 430, 48, 1.7
_MONEY, _SIGN = "$", 0.16
"""A sign that stands out over and under the figures, and what it needs."""

_LARGEST, _PAD = 330, 14
_LABEL, _LEAST_LABEL, _LABEL_SHARE = 62, 34, 0.8
_LEADING = 0.96
"""The line height of ``.value``: a figure has nothing under its foot."""

_CLEAR, _PHOTO = 34, 230
_ENDLESS = 10_000.0


class _Row(NumberRow):
    """A number, what it counts and a detail, at their sizes."""

    @property
    def height(self) -> float:
        return max(self.value.height, self.label.height + self.detail.height) + _PAD

    def drawn(self, height: float) -> str:
        """The figure, and beside it what it says."""
        said = Look("div", "plain said", self.label.size)
        more = Look("div", "plain said", self.detail.size)
        return (
            f'<div class="stat-card" style="height:{height:.0f}px">'
            f"{line(self.point.title, Look('div', 'tall value', self.value.size))}"
            f'<div class="beside">{line(self.point.body, said)}'
            f"{line(self.point.detail, more)}</div></div>"
        )


@dataclass(frozen=True)
class _Column:
    """How wide the column of the figures is, and how far each of them is widened."""

    first: float
    wide: float


@dataclass(frozen=True)
class _Rows:
    """The rows, all as tall as the tallest, with their figures in one column."""

    rows: tuple[_Row, ...]
    column: _Column
    extra: float = 0
    is_whole: bool = True

    @property
    def fits(self) -> bool:
        return self.is_whole and all(each.fits for each in self.rows)

    @property
    def row(self) -> float:
        return max((each.height for each in self.rows), default=0) + self.extra

    @property
    def height(self) -> float:
        return self.row * len(self.rows)

    def drawn(self, top: float) -> str:
        """The rows from ``top`` down."""
        return (
            f'<div class="figures" data-block data-room="{self.height:.0f}" '
            f'style="{Place(MARGIN, top, WIDTH).css()};'
            f'--first:{self.column.first:.0f}px;--wide:{self.column.wide:.2f}">'
            + "".join(each.drawn(self.row) for each in self.rows)
            + "</div>"
        )


def _stands_out(points: Sequence[Point]) -> float:
    """What signs and accents need beyond the lines of the figures, in type sizes."""
    said = "".join(each.title for each in points)
    marks = marks_of(said)
    spill = 2 * max(marks.above(_LEADING), marks.below(_LEADING))
    return max(_SIGN if _MONEY in said else 0, spill)


def _set(points: Sequence[Point], size: int) -> _Rows:
    """The rows with figures of ``size``, and texts that shrink with them."""
    widest = max((line_width(each.title, TALL, size) for each in points), default=1)
    wide = min(_WIDEST_SHAPE, max(1.0, _WIDEST / widest))
    first = widest * wide * 1.02 + _GUTTER
    beside = WIDTH - first
    figure = replace(tall(size, size), wrap=False, leading=_LEADING)
    small = Room(beside, size * _LEADING * _LABEL_SHARE)
    label = min(
        (fit(each.body, plain(_LABEL), small).size for each in points), default=_LABEL
    )
    said = plain(label, label)
    room = Room(beside, _ENDLESS)
    rows = tuple(
        _Row(
            each,
            fit(each.title, figure, Room(_WIDEST, _ENDLESS)),
            fit(each.body, said, room),
            fit(each.detail, plain(_LEAST_LABEL), room),
        )
        for each in points
    )
    return _Rows(rows, _Column(first, wide), size * _stands_out(points))


def _rows(points: Sequence[Point], room: float) -> _Rows:
    """The rows with the largest figures at which they fit ``room``."""
    for size in range(_LARGEST, SMALLEST_TALL - 1, -6):
        found = _set(points, size)
        if found.fits and found.height <= room:
            return found
    return replace(found, is_whole=not points)


def _table(photo: int, slide: FamilySlide) -> DrawnSlide:
    """The numbers in the ground, under what is said in the sky."""
    foot = foot_of(slide)
    head, room = lay_sky(slide, Share(foot, _rows(slide.points, 0).height, photo))
    rows = _rows(slide.points, room)
    top, high = foot - rows.height, head.end + _CLEAR / 2
    front = level_ridge(slide.number, Gap(high, top - _CLEAR / 2))
    roof = arch(slide.number, max(high, top - photo))
    shown, variables = seen_through(slide.picture if photo else None, roof, front)
    markup = shown + head.drawn(slide) + rows.drawn(top) + tag() + note(slide)
    return DrawnSlide(markup, "medidas", variables, head.fits and rows.fits)


def draw_numbers(slide: FamilySlide) -> DrawnSlide:
    """The numbers, with the photo behind the hill where it has room."""
    photos = (_PHOTO, 0) if slide.picture else (0,)
    return first_that_fits(slide, [partial(_table, photo) for photo in photos])


__all__ = ["draw_numbers"]
