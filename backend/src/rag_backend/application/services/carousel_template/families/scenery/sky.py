"""Weather and sky, in lines that go on from one slide to the next.

Every function draws for the slide that begins at ``start`` in the long picture, inside
the stretch of its height that is free of texts.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

SLIDE = 1080
_COLUMN, _ROW = 212, 150
_OVER_EDGE = 40
_ROOM_FOR_WIND = 150
_SPREAD = (0.18, 0.74, 0.42, 0.9, 0.05, 0.6, 0.33)
_STAR = "M0 -{r}L{s} -{s}L{r} 0L{s} {s}L0 {r}L-{s} {s}L-{r} 0L-{s} -{s}Z"


@dataclass(frozen=True)
class Air:
    """The free part of the sky of one slide, from ``top`` down to ``bottom``."""

    start: int
    top: float
    bottom: float


@dataclass(frozen=True)
class Busy:
    """Where something large stands: between ``left`` and ``right``, below ``top``."""

    left: float
    right: float
    top: float = 0

    def hides(self, x: float, y: float) -> bool:
        """Whether a star at ``x`` and ``y`` would touch it."""
        return self.left - 24 < x < self.right + 24 and y > self.top - 30


def _spots(air: Air, tall: float) -> Iterator[tuple[int, float, float]]:
    """Places scattered over the long picture, those that lie in ``air``."""
    first = air.start // _COLUMN
    for column in range(first, first + SLIDE // _COLUMN + 2):
        for row in range(12):
            seed = column * 5 + row * 3
            x = (column + _SPREAD[seed % 7]) * _COLUMN - air.start
            y = (row + _SPREAD[(seed + column) % 7]) * _ROW
            if (
                air.top <= y
                and y + tall <= air.bottom
                and -_OVER_EDGE < x < SLIDE + _OVER_EDGE
            ):
                yield seed, x, y


def _lines(path: str, thick: int, color: str = "lp") -> str:
    return (
        f'<g class="sc"><path class="{color}" stroke-width="{thick}" d="{path}"/></g>'
        if path
        else ""
    )


def rain(air: Air, busy: Sequence[Busy] = ()) -> str:
    """Slanted strokes, as few as a hand would draw, none half behind what is busy."""
    drawn = (
        f"M{x:.0f} {y:.0f}l{-28 - seed % 3 * 5} {72 + seed % 3 * 13}"
        for seed, x, y in _spots(air, 98)
        if seed % 2 and not any(each.hides(x, y + 80) for each in busy)
    )
    return _lines("".join(drawn), 10)


def stars(air: Air, busy: Sequence[Busy] = ()) -> str:
    """Small crooked stars, none half behind what is ``busy``."""
    drawn = "".join(
        f'<path class="{"s" if seed % 4 == 0 else "p"}" '
        f'transform="translate({x:.0f} {y:.0f})" '
        f'd="{_STAR.format(r=9 + seed % 3 * 5, s=3 + seed % 3)}"/>'
        for seed, x, y in _spots(air, 20)
        if seed % 3 and not any(each.hides(x, y) for each in busy)
    )
    return f'<g class="sc">{drawn}</g>' if drawn else ""


def wind(air: Air) -> str:
    """Long strokes that curl at their end."""
    if air.bottom - air.top < _ROOM_FOR_WIND:
        return ""
    middle = (air.top + air.bottom) / 2
    return _lines(
        f"M-20 {middle:.0f}C200 {middle - 50:.0f} 420 {middle + 40:.0f} 640 "
        f"{middle - 10:.0f}C740 {middle - 34:.0f} 736 {middle - 104:.0f} 676 "
        f"{middle - 92:.0f}M420 {middle + 62:.0f}C640 {middle + 30:.0f} 860 "
        f"{middle + 80:.0f} 1100 {middle + 34:.0f}",
        10,
    )


def bolt(left: float, top: float, foot: float) -> str:
    """One flash from ``top`` down to ``foot``, 190 wide."""
    tall = foot - top
    points = ((190, 0), (0, 0.51), (100, 0.46), (-62, 1), (-10, 0.55), (82, 0))
    path = "L".join(f"{left + x:.0f} {top + tall * y:.0f}" for x, y in points)
    return f'<g class="sc"><path class="s" d="M{path}Z"/></g>'


def disc(x: float, y: float, radius: float) -> str:
    """The sun or the moon: a circle that is not quite round."""
    turns = [math.tau * step / 8 for step in range(8)]
    off = (1, 0.97, 1.02, 0.98, 1.01, 0.97, 1, 1.02)
    at = [
        (x + radius * by * math.cos(a), y + radius * by * math.sin(a))
        for a, by in zip(turns, off, strict=True)
    ]
    path = "".join(
        f"A{radius:.0f} {radius:.0f} 0 0 1 {a:.0f} {b:.0f}" for a, b in [*at[1:], at[0]]
    )
    return f'<path class="disc" d="M{at[0][0]:.0f} {at[0][1]:.0f}{path}Z"/>'


__all__ = ["SLIDE", "Air", "Busy", "bolt", "disc", "rain", "stars", "wind"]
