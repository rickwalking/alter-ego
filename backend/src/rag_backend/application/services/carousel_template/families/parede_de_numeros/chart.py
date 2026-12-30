"""The charts of the wall: columns and a curve that grow to the right.

They measure nothing: the last column is where the deck has come to. A slide with
numbers draws them as large as they are instead. A photo is seen through the shapes.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_WIDTH,
    Place,
    drawing,
    picture_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    Picture,
)

_COLUMNS, _COLUMN = 13, 70
_PITCH = (SLIDE_WIDTH + SLIDE_WIDTH / _COLUMNS - _COLUMN) / _COLUMNS
_GROWTH = 1.12
_BEND = 2.2
_CURVE_STEPS = 24
_MARKS = (380, 780)
COUNT = 250
"""The type size of the number of a slide."""

SHAPE = "--shape"
"""The CSS variable with the outline a photo is cut to."""

Points = Sequence[tuple[float, float]]


@dataclass(frozen=True)
class Chart:
    """A shape that stands on ``base`` and is ``height`` tall at its right end."""

    base: float
    height: float


def column_share(right: float) -> float:
    """How tall the last column that starts before ``right`` is, against the tallest."""
    last = min(_COLUMNS - 1, int(right // _PITCH))
    return _GROWTH ** (last - _COLUMNS + 1)


def curve_share(right: float) -> float:
    """How tall the curve is at ``right``, against its end."""
    return math.expm1(_BEND * right / SLIDE_WIDTH) / math.expm1(_BEND)


def _column_outline(chart: Chart) -> Points:
    """The columns as one outline; between two of them it runs along the base."""
    found: list[tuple[float, float]] = []
    for at in range(_COLUMNS):
        left = at * _PITCH
        top = chart.base - chart.height * _GROWTH ** (at - _COLUMNS + 1)
        right = left + _COLUMN
        found += [(left, chart.base), (left, top), (right, top), (right, chart.base)]
    return found


def _curve_outline(chart: Chart) -> Points:
    rights = [SLIDE_WIDTH * step / _CURVE_STEPS for step in range(_CURVE_STEPS + 1)]
    line = [(each, chart.base - chart.height * curve_share(each)) for each in rights]
    return [(0, chart.base), *line, (SLIDE_WIDTH, chart.base)]


def _cut(outline: Points) -> dict[str, str]:
    points = ",".join(f"{left:.0f}px {top:.0f}px" for left, top in outline)
    return {SHAPE: f"polygon({points})"}


def _filled(outline: Points, color: str) -> str:
    points = " ".join(f"{left:.0f},{top:.0f}" for left, top in outline)
    return f'<polygon class="{color}" points="{points}"/>'


def _shown(
    chart: Chart, outline: Points, picture: Picture | None
) -> tuple[str, dict[str, str]]:
    """The photo behind ``outline``, which is measured from the top of the slide."""
    top = chart.base - chart.height
    moved = [(left, own - top) for left, own in outline]
    place = Place(0, top, SLIDE_WIDTH, chart.height)
    return picture_block(picture, place, "cut"), _cut(moved)


def columns(
    chart: Chart, picture: Picture | None, colors: tuple[str, str]
) -> tuple[str, dict[str, str]]:
    """The columns, seen through to the photo; ``colors`` are all and the last one."""
    outline = _column_outline(chart)
    if picture is not None:
        return _shown(chart, outline, picture)
    every, last = colors
    drawn = _filled(outline[:-4], every) + _filled(outline[-4:], last)
    return drawing(drawn), {}


def curve(chart: Chart, picture: Picture | None) -> tuple[str, dict[str, str]]:
    """The area under a curve, seen through to the photo, on its axis."""
    outline = _curve_outline(chart)
    axis = f'<path class="axis" d="M0 {chart.base:.0f} H{SLIDE_WIDTH}"/>'
    axis += "".join(
        f'<circle class="mint" cx="{at}" '
        f'cy="{chart.base - chart.height * curve_share(at):.0f}" r="17"/>'
        for at in _MARKS
    )
    if picture is None:
        return drawing(_filled(outline, "hot") + axis), {}
    shown, shape = _shown(chart, outline, picture)
    return shown + drawing(axis), shape


def figure(sign: str, right: float, foot: float) -> str:
    """The number of a slide in the row, on ``foot`` and ending at ``right``."""
    return drawing(
        f'<text class="figure count" x="{right:.0f}" y="{foot:.0f}" '
        f'font-size="{COUNT}" text-anchor="end">{sign}</text>'
    )


__all__ = [
    "COUNT",
    "Chart",
    "column_share",
    "columns",
    "curve",
    "curve_share",
    "figure",
]
