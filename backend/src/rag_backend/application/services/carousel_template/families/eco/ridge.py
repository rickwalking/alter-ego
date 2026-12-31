"""The hill line: one curve that runs through all slides of a carousel.

Where it crosses from a slide to the next is a matter of the place alone, so both draw
the same point without knowing each other. Between the edges it goes where the texts
leave it room.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import pairwise

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
)

_CROSSINGS = ((640, 0.0), (590, -0.18), (670, 0.12), (610, 0.16), (655, -0.12))
"""How low the line lies at an edge and how steeply it falls there, taken in turns."""

_STEP = 6
"""How finely the line is looked at, in pixels."""


@dataclass(frozen=True)
class Node:
    """A point of the line and how it runs through it; a valley may have two ways."""

    left: float
    top: float
    falls: float = 0
    leaves: float | None = None

    @property
    def out(self) -> float:
        """How the line leaves the point."""
        return self.falls if self.leaves is None else self.leaves


def crossing(edge: int, *, at_end: bool) -> Node:
    """Where the line crosses the right edge of the slide ``edge``."""
    top, falls = _CROSSINGS[edge % len(_CROSSINGS)]
    return Node(SLIDE_WIDTH if at_end else 0, top, falls)


def _between(start: Node, end: Node, left: float) -> float:
    """How low the line is at ``left``: a cubic with the falls of both ends."""
    wide = end.left - start.left
    part = (left - start.left) / wide
    rest = 1 - part
    first = start.top + start.out * wide / 3
    second = end.top - end.falls * wide / 3
    return (
        rest**3 * start.top
        + 3 * rest * rest * part * first
        + 3 * rest * part * part * second
        + part**3 * end.top
    )


@dataclass(frozen=True)
class Ridge:
    """The line within one slide, from its left edge to its right one."""

    nodes: tuple[Node, ...]

    def top(self, left: float) -> float:
        """How low the line lies at ``left``."""
        at = min(max(left, 0.0), float(SLIDE_WIDTH))
        for start, end in pairwise(self.nodes):
            if at <= end.left:
                return _between(start, end, at)
        return self.nodes[-1].top

    @cached_property
    def _tops(self) -> tuple[float, ...]:
        return tuple(self.top(at) for at in range(0, SLIDE_WIDTH + 1, _STEP))

    def _part(self, left: float, right: float) -> tuple[float, ...]:
        first = max(0, int(left // _STEP))
        return self._tops[first : int(right // _STEP) + 2]

    def highest(self, left: float = 0, right: float = SLIDE_WIDTH) -> float:
        """The least of the line between both: a text over it must end before."""
        return min(self._part(left, right))

    def lowest(self, left: float = 0, right: float = SLIDE_WIDTH) -> float:
        """The most of the line between both: a text under it must start after."""
        return max(self._part(left, right))

    def curve(self) -> str:
        """The line as a path."""
        first = self.nodes[0]
        drawn = [f"M{first.left:.0f} {first.top:.1f}"]
        for start, end in pairwise(self.nodes):
            third = (end.left - start.left) / 3
            drawn.append(
                f"C{start.left + third:.1f} {start.top + start.out * third:.1f} "
                f"{end.left - third:.1f} {end.top - end.falls * third:.1f} "
                f"{end.left:.0f} {end.top:.1f}"
            )
        return "".join(drawn)

    def pieces(self, high: float, low: float) -> str:
        """The parts of the line that lie between ``high`` and ``low``, as a path."""
        drawn, is_on = "", False
        for at, top in enumerate(self._tops):
            if high <= top <= low:
                drawn += f"{'L' if is_on else 'M'}{at * _STEP} {top:.1f}"
            is_on = high <= top <= low
        return drawn

    def ground(self, color: str, foot: float = SLIDE_HEIGHT) -> str:
        """All that lies under the line, down to ``foot``."""
        return f'<path class="{color}" d="{self.curve()}V{foot:.0f}H0Z"/>'

    def cut(self, top: float) -> str:
        """The ground as an outline measured from ``top``, to see a photo through."""
        line = ",".join(
            f"{at * _STEP}px {low - top:.0f}px" for at, low in enumerate(self._tops)
        )
        return f"polygon({line},100% 100%,0 100%)"

    def lowered(self, by: float) -> Ridge:
        """The same line, ``by`` pixels lower."""
        return Ridge(
            tuple(
                Node(each.left, each.top + by, each.falls, each.leaves)
                for each in self.nodes
            )
        )


def ridge_of(number: int, inner: Sequence[Node]) -> Ridge:
    """The line of the slide ``number`` through the ``inner`` points."""
    return Ridge((
        crossing(number - 1, at_end=False),
        *inner,
        crossing(number, at_end=True),
    ))


_SHOULDER, _DIP = 74, 26


def deepest(number: int) -> float:
    """The lower one of both crossings of a slide."""
    return max(
        crossing(number - 1, at_end=False).top, crossing(number, at_end=True).top
    )


def shallowest(number: int) -> float:
    """The higher one of both crossings of a slide."""
    return min(
        crossing(number - 1, at_end=False).top, crossing(number, at_end=True).top
    )


@dataclass(frozen=True)
class Gap:
    """What a line has to go through: it lies between ``high`` and ``low``.

    Up to ``right`` there are texts under it; behind that it may lie lower. ``middle``
    is how low it lies half of the way; without one it is as low as it can be.
    """

    high: float
    low: float
    right: float = SLIDE_WIDTH
    middle: float | None = None


def level_ridge(number: int, gap: Gap) -> Ridge:
    """A line between the texts of the sky and those of the ground.

    It goes straight to where it crosses into the next slide when that is between both,
    and turns there beside the texts when it is not.
    """
    first, last = crossing(number - 1, at_end=False), crossing(number, at_end=True)
    high, low = gap.high, gap.low
    side = SLIDE_WIDTH - _SHOULDER
    end = side if last.top < high else max(SLIDE_WIDTH * 0.6, min(gap.right, side))
    steep = (_SHOULDER, end)
    level = low - 4 if gap.middle is None else gap.middle
    inner = [
        Node(at, level, 0)
        for at, edge in zip(steep, (first, last), strict=True)
        if not high <= edge.top <= low
    ]
    dip = _DIP if inner and gap.middle is None else 0
    middle = Node(end * 0.5, level - dip, 0)
    nodes = sorted([*inner, middle], key=lambda each: each.left)
    return Ridge((first, *nodes, last))


__all__ = [
    "Gap",
    "Node",
    "Ridge",
    "crossing",
    "deepest",
    "level_ridge",
    "ridge_of",
    "shallowest",
]
