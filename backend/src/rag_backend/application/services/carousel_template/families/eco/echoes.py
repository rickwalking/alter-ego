"""The echo: a word that runs along the hill line, or falls into a valley, and fades."""

from __future__ import annotations

import html
import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_WIDTH,
)

from .lettering import FAT, MARGIN
from .ridge import Ridge

_CAPITAL, _TAIL = 0.74, 0.17
_TAILED = frozenset("gjpqyçQÇ")
_STEP = 10
_CLEAR = 26
"""What stays free between a letter and the line."""

_SMALLEST = 34
_FADES = (0.86, 0.7, 0.55, 0.42, 0.32, 0.24)

Points = Sequence[tuple[float, float]]


def _tall(word: str) -> float:
    """How far a word goes under its foot, in type sizes."""
    return _TAIL if _TAILED & set(word) else 0.02


@dataclass(frozen=True)
class Slope:
    """The part of the line between two sides, a word runs under it."""

    ridge: Ridge
    left: float
    right: float

    def under(self, deep: float) -> list[tuple[float, float]]:
        """The points ``deep`` pixels into the ground, square to the line."""
        found = []
        for at in range(0, SLIDE_WIDTH + 1, _STEP):
            rise = (self.ridge.top(at + 1) - self.ridge.top(at - 1)) / 2
            long = math.hypot(1, rise)
            left = at - deep * rise / long
            if self.left <= left <= self.right:
                found.append((left, self.ridge.top(at) + deep / long))
        return found


def _length(points: Points) -> float:
    return sum(math.dist(*pair) for pair in pairwise(points))


def _from(points: Points, start: float) -> Points:
    """The points after ``start`` pixels of the way."""
    gone = 0.0
    for at, pair in enumerate(pairwise(points)):
        gone += math.dist(*pair)
        if gone >= start:
            return points[at + 1 :]
    return points[-1:]


def _path(points: Points) -> str:
    return "M" + "L".join(f"{left:.0f} {top:.0f}" for left, top in points)


def _run(word: str, size: float, way: tuple[Points, str]) -> str:
    """The word on a way of its own, which only its own slide has the name of."""
    points, name = way
    return (
        f'<path id="{name}" d="{_path(points)}" fill="none"/>'
        f'<text class="echo" font-size="{size:.0f}">'
        f'<textPath href="#{name}">{html.escape(word)}</textPath></text>'
    )


def _deep(size: float) -> float:
    return _CLEAR + _CAPITAL * size


def _is_over(word: str, size: float, way: tuple[Points, float]) -> bool:
    """Whether the word on its way stays over a height."""
    points, floor = way
    wide, gone = FAT.width(word) * size, 0.0
    for pair in pairwise(points):
        gone += math.dist(*pair)
        if pair[1][1] + _tall(word) * size > floor:
            return False
        if gone >= wide:
            return True
    return False


def largest_run(word: str, slope: Slope, floor: float) -> int:
    """The largest size at which the word runs down the slope over ``floor``."""
    size = 330
    while size > _SMALLEST and not _is_over(
        word, size, (slope.under(_deep(size)), floor)
    ):
        size -= 4
    return size


@dataclass(frozen=True)
class Fading:
    """How an echo gets smaller: its first size, the next one's share, how many.

    ``name`` is the one of its ways, which no other echo of the page has.
    """

    size: float
    share: float
    most: int
    name: str

    def sizes(self) -> Iterator[float]:
        """Each size, until it is too small to be read."""
        for turn in range(self.most):
            size = self.size * self.share**turn
            if size < _SMALLEST:
                return
            yield size


def running(word: str, slope: Slope, fading: Fading) -> str:
    """The word again and again along the slope, each time smaller."""
    drawn, start = "", 0.0
    for turn, size in enumerate(fading.sizes()):
        points = slope.under(_deep(size))
        wide = FAT.width(word) * size
        if start + wide > _length(points):
            continue
        drawn += _run(word, size, (_from(points, start), f"{fading.name}-{turn}"))
        start += wide + size * 0.42
    return drawn


@dataclass(frozen=True)
class Valley:
    """The sky between two slopes, from ``top`` down to its lowest point."""

    ridge: Ridge
    middle: float
    top: float

    def sides(self, low: float) -> tuple[float, float]:
        """Both sides of the sky at the height ``low``."""
        found = []
        for step in (-_STEP, _STEP):
            at = self.middle
            while MARGIN < at < SLIDE_WIDTH - MARGIN and self.ridge.top(at) > low:
                at += step
            found.append(at)
        return found[0], found[1]


def falling(word: str, valley: Valley, most: int = 230) -> str:
    """The word line under line in the valley, each as wide as there is sky."""
    drawn, top, size = "", valley.top, float(most)
    for fade in _FADES:
        left, right = 0.0, 0.0
        while size >= _SMALLEST:
            foot = top + _CAPITAL * size
            left, right = valley.sides(foot + _tall(word) * size + _CLEAR / 2)
            if FAT.width(word) * size + 2 * _CLEAR <= right - left:
                break
            size -= 2
        if size < _SMALLEST:
            break
        drawn += (
            f'<text class="call" opacity="{fade}" '
            f'x="{(left + right) / 2:.0f}" y="{foot:.0f}" '
            f'font-size="{size:.0f}" text-anchor="middle">{html.escape(word)}</text>'
        )
        top = foot + (_tall(word) + 0.12) * size
        size *= 0.86
    return drawn


__all__ = [
    "Fading",
    "Slope",
    "Valley",
    "falling",
    "largest_run",
    "running",
]
