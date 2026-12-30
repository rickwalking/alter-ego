"""Paper torn by hand and price bursts, drawn as shapes of one flat colour."""

from __future__ import annotations

import math
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
)

from .lettering import (
    BRUSH,
)

_TORN = (
    ((0, 26), (90, 12), (300, 23), (520, 0), (760, 15), (1080, -16)),
    ((0, 20), (380, -6), (700, 16), (1080, 0)),
    ((0, 0), (500, -18), (1080, 6)),
)
"""Three edges, as distances from the height they are torn at."""

TORN_DEPTH = 26
_UNEVEN = (0.0, 0.05, 0.02, 0.07, 0.03)
_ARROW = (
    "M-92 14 C-60 2 -20 -2 22 -4 L6 -44 C4 -58 18 -62 28 -54 L96 -6 "
    "C106 2 104 14 94 20 L26 62 C14 70 2 62 6 48 L20 28 "
    "C-20 30 -54 36 -82 46 C-104 50 -112 22 -92 14Z"
)


@dataclass(frozen=True)
class Burst:
    """A star of ``spikes`` around a point, ``across`` wide and ``down`` tall."""

    left: float
    top: float
    across: float
    down: float
    spikes: int = 17

    def points(self) -> str:
        """The outline; its spikes are uneven, as if cut with scissors."""
        found = []
        for step in range(self.spikes * 2):
            angle = math.pi * step / self.spikes - math.pi / 2
            depth = 0.79 if step % 2 else 1 - _UNEVEN[step // 2 % len(_UNEVEN)]
            across = self.left + self.across * depth * math.cos(angle)
            down = self.top + self.down * depth * math.sin(angle)
            found.append(f"{across:.0f},{down:.0f}")
        return " ".join(found)


def burst(shape: Burst, color: str) -> str:
    """A burst in one of the poster's colours."""
    return f'<polygon class="{color}" points="{shape.points()}"/>'


def torn(top: float, color: str, edge: int = 0) -> str:
    """A sheet from ``top`` down to the end of the slide, torn along its upper edge."""
    line = " L".join(f"{left} {top + by:.0f}" for left, by in _TORN[edge])
    return f'<path class="{color}" d="M{line} V{SLIDE_HEIGHT} H0Z"/>'


def torn_until(bottom: float, color: str, edge: int = 1) -> str:
    """A sheet from the top of the slide to ``bottom``, torn along its lower edge."""
    line = " L".join(f"{left} {bottom + by:.0f}" for left, by in reversed(_TORN[edge]))
    return f'<path class="{color}" d="M0 0 H{SLIDE_WIDTH} L{line}Z"/>'


def arrow(left: float, top: float, color: str) -> str:
    """A brushed arrow to the next slide, which needs no words in any language."""
    return (
        f'<path class="{color}" d="{_ARROW}" '
        f'transform="translate({left:.0f} {top:.0f}) rotate(-8)"/>'
    )


def numeral(sign: str, shape: Burst, color: str) -> str:
    """A brushed number or sign in the middle of ``shape``, as large as it holds."""
    size = min(shape.down * 1.25, shape.across * 1.2 / BRUSH.width(sign))
    return (
        f'<text class="brush {color}" x="{shape.left:.0f}" '
        f'y="{shape.top + size * 0.34:.0f}" font-size="{size:.0f}" '
        f'text-anchor="middle">{sign}</text>'
    )


__all__ = [
    "TORN_DEPTH",
    "Burst",
    "arrow",
    "burst",
    "numeral",
    "torn",
    "torn_until",
]
