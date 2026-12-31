"""The slide of numbers: painted boards in the window, as a shop writes its prices."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Point,
    Room,
    SetText,
    first_that_fits,
    fit,
    line,
)

from .front import OPENING_GAP, Box, inner, opening, panel, rolled, sign_over
from .lettering import SMALLEST, painted, plain
from .scene import Parts, shop
from .street import FOOT

_LEFT, _WIDE, _VALUE = 92, 896, 420
_GAP, _MOST, _USUAL, _LEAST_VALUE = 18, 230, 150, 44
_LOWEST = 60
_COLORS = ("paper", "deep", "plate", "paper")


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

    def drawn(self, tall: float, color: str) -> str:
        return (
            f'<div class="stat-card" style="height:{tall:.0f}px;'
            f'margin-bottom:{_GAP}px;--ink:var(--on_{color})">'
            f'<div style="flex:0 0 {_VALUE}px">'
            f"{line(self.point.title, Look('div', 'value', self.value.size))}</div>"
            f'<div class="label">'
            f"{line(self.point.body, Look('div', 'plain said', self.label.size))}"
            f"{line(self.point.detail, Look('div', 'plain detail', self.detail.size))}"
            "</div></div>"
        )


def _row(point: Point, size: int, tall: float) -> _Row:
    said = Room(_WIDE - _VALUE - 40, (tall - 20) * (0.6 if point.detail else 1))
    value = fit(
        point.title,
        replace(painted(size, _LEAST_VALUE), wrap=False),
        Room(_VALUE - 50, tall),
    )
    return _Row(
        point,
        value,
        fit(point.body, plain(48), said),
        fit(point.detail, plain(36), Room(said.width, (tall - 20) * 0.4)),
    )


def _rows(points: Sequence[Point], tall: float) -> list[_Row]:
    """All numbers at the size that the widest of them allows."""
    largest = max(_LEAST_VALUE, round(min(150, tall * 0.62)))
    least = min(
        (_row(each, largest, tall).value.size for each in points), default=largest
    )
    return [_row(each, least, tall) for each in points]


@dataclass(frozen=True)
class _Prices:
    """The boards one under the other between ``first`` and the pavement."""

    slide: FamilySlide
    first: float

    @property
    def count(self) -> int:
        return len(self.slide.points)

    @property
    def pitch(self) -> float:
        return min((FOOT - 12 - self.first) / max(1, self.count), _MOST)

    @property
    def tall(self) -> float:
        return self.pitch - _GAP

    @property
    def start(self) -> float:
        """Where the first board begins, with the same room over them and under them."""
        return self.first + (FOOT - 12 - self.first - self.pitch * self.count) / 2

    def _box(self, at: int) -> Box:
        top = self.start + at * self.pitch
        return Box(_LEFT, top, _LEFT + _WIDE, top + self.tall)

    def shapes(self, begin: float) -> str:
        """The boards on two cords that hang from ``begin``."""
        if not self.count:
            return ""
        end = self.start + self.pitch * self.count - 40
        cords = "".join(f"M{x} {begin:.0f}V{end:.0f}" for x in (170, 910))
        return f'<path class="rule" d="{cords}"/>' + "".join(
            panel(self._box(at), f"{_COLORS[at % 4]} edge-line", at)
            for at in range(self.count)
        )

    def texts(self, rows: Sequence[_Row]) -> str:
        items = "".join(
            row.drawn(self.tall, _COLORS[at % 4]) for at, row in enumerate(rows)
        )
        return (
            f'<div class="numbers" data-block '
            f'data-room="{self.pitch * self.count:.0f}" '
            f'style="{Place(_LEFT, self.start, _WIDE).css()}">{items}</div>'
        )


def _prices(slide: FamilySlide, title: float, behind: float) -> DrawnSlide:
    """The boards on their cords, under ``behind`` pixels of a photo."""
    is_tight = title < _USUAL
    sign = sign_over(slide, Room(title, 460), reading=SMALLEST if is_tight else 42)
    top = sign.end + (14 if is_tight else OPENING_GAP)
    shutter, begin = ("", inner(top).top) if slide.picture else rolled(slide, top)
    prices = _Prices(slide, begin + behind + 26)
    rows = _rows(slide.points, prices.tall)
    ground = "night" if slide.picture else "pale"
    parts = Parts(
        top,
        sign.shapes() + opening(slide, top, ground) + shutter,
        prices.shapes(begin),
        sign.texts() + prices.texts(rows),
        sign.fits and prices.tall > _LOWEST and all(row.fits for row in rows),
        prices.start,
    )
    return shop(slide, "precos-na-vitrine", parts)


def draw_numbers(slide: FamilySlide) -> DrawnSlide:
    """The numbers in the window of a shop."""
    sizes = [(230, 0), (150, 0), (120, 0)]
    if slide.picture:
        sizes[:0] = [(230, 170), (150, 130)]
    ways = [partial(_prices, title=title, behind=behind) for title, behind in sizes]
    return first_that_fits(slide, ways)


__all__ = ["draw_numbers"]
