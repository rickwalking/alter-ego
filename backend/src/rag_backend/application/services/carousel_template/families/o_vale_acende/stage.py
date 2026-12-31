"""Where the buildings and the things of a scene stand on a slide."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import SLIDE_WIDTH
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Building,
    Piece,
    Stand,
    Street,
    drawn,
    placed,
)
from rag_backend.application.services.carousel_template.families.scenery.sky import (
    Busy,
    bolt,
)

from .valley import FOOT, View, ground

_TALL = frozenset({Street.TREE, Street.PINE, Street.PALM, Street.LAMP, Street.TANK})
"""What stands behind a building; the others stand in front of it."""

_LARGEST, _WIDEST = 1.16, 960
_OVER = 56
"""What is free between the texts and a roof."""

_FRONT = FOOT + 16
_EDGE = 24
_BOLT_LEFT, _BOLT_TOP = 868, 150
_WATER = 150
_SEEN = 0.6
"""How much of a tree must be free beside a building, or it is not drawn."""

_MIDDLE = SLIDE_WIDTH / 2


@dataclass(frozen=True)
class Set:
    """A building at the scale its place allows."""

    piece: Building
    left: float
    scale: float

    @property
    def width(self) -> float:
        return drawn(self.piece).width * self.scale

    @property
    def top(self) -> float:
        return FOOT - drawn(self.piece).height * self.scale

    @property
    def right(self) -> float:
        return self.left + self.width


def scaled(piece: Piece, tall: float, wide: float) -> float:
    """The largest scale at which ``piece`` is no taller and no wider than that."""
    found = drawn(piece)
    return min(_LARGEST, tall / found.height, wide / found.width)


def _raised(view: View, one: Set, wall: str) -> str:
    return placed(one.piece, Stand(one.left, FOOT, one.scale, view.lights, wall))


def _beside(view: View, one: Set) -> tuple[str, str, tuple[Busy, ...]]:
    """A thing on the wider free side of ``one``: behind or in front, and where."""
    thing = view.scene.things[0]
    found = drawn(thing)
    before, after = one.left, SLIDE_WIDTH - one.right
    tall = FOOT - view.free - _OVER
    if thing in _TALL:
        scale = min(1.2, tall / found.height)
        wide = found.width * scale
        if max(before, after) < wide * _SEEN:
            return "", "", ()
        left = one.right - wide * 0.3 if after > before else one.left - wide * 0.7
        left = min(max(left, -wide * 0.25), SLIDE_WIDTH - wide * 0.75)
        where = Busy(left, left + wide, FOOT - found.height * scale)
        return placed(thing, Stand(left, FOOT, scale, view.lights)), "", (where,)
    wide = found.width
    left = SLIDE_WIDTH - wide - _EDGE if after > before else _EDGE
    return "", placed(thing, Stand(left, _FRONT, 1, view.lights)), ()


def _flooded(houses: str, boat: float) -> str:
    """The houses in high water, from edge to edge, and a boat at ``boat``."""
    top = FOOT - _WATER
    wave = (
        f"M0 {top + 12}C180 {top - 18} 360 {top + 24} 520 {top + 2}"
        f"C700 {top - 22} 880 {top + 16} 1080 {top - 12}"
    )
    lines = (
        f"M20 {top + 60}C160 {top + 34} 260 {top + 64} 390 {top + 42}"
        f"M60 {top + 116}C210 {top + 86} 330 {top + 120} 470 {top + 94}"
        f"M600 {top + 126}C760 {top + 96} 860 {top + 128} 1010 {top + 104}"
    )
    moored = Stand(boat, FOOT - 24, 1, flipped=boat < _MIDDLE)
    return (
        f'<path class="deep" d="{wave}V1350H0Z"/>{houses}'
        f'<path class="river" stroke-width="10" d="{wave}{lines}"/>'
        + placed(Street.BOAT, moored)
    )


def _finished(view: View, houses: Sequence[tuple[Set, str]]) -> str:
    """The whole drawing: sky, valley, ``houses`` with their walls, and the street."""
    busy = tuple(Busy(one.left, one.right, one.top) for one, _ in houses)
    raised = "".join(_raised(view, one, wall) for one, wall in houses)
    first = houses[0][0]
    if view.scene.weather.flood:
        is_right = first.left > SLIDE_WIDTH - first.right
        return replace(view, busy=busy).drawn() + _flooded(
            raised, 30 if is_right else 670
        )
    behind, front, where = _beside(view, first) if len(houses) == 1 else ("", "", ())
    seen = replace(view, busy=busy + where)
    return seen.drawn() + behind + raised + ground(view.slide) + front


def one_house(view: View) -> str:
    """One large building with something beside it."""
    piece, side = view.scene.building, view.slide.number % 2
    scale = scaled(piece, FOOT - view.free - _OVER, _WIDEST)
    wide = drawn(piece).width * scale
    one = Set(piece, (SLIDE_WIDTH - wide) * (0.62 if side else 0.36), scale)
    wall = "--paper" if side or view.sky == "sun" else "--pale"
    return _finished(view, [(one, wall)])


def two_houses(view: View) -> str:
    """Two buildings side by side, cut by the edges, and something between them."""
    tall, half = FOOT - view.free - _OVER, 580
    first, second = view.scene.building, view.scene.beside
    two_scale = scaled(second, tall * 0.94, half)
    one = Set(first, -18, scaled(first, tall, half))
    two = Set(second, SLIDE_WIDTH + 18 - drawn(second).width * two_scale, two_scale)
    houses = _finished(view, [(two, "--pale"), (one, "--paper")])
    if view.scene.weather.flood:
        return houses
    thing = next(
        (each for each in view.scene.things if each not in _TALL), Street.BICYCLE
    )
    middle = (one.right + two.left) / 2 - drawn(thing).width / 2
    return houses + placed(thing, Stand(middle, _FRONT, 1, view.lights))


def struck_house(view: View) -> str:
    """A building under a flash, which comes down beside the texts."""
    piece = view.scene.building
    scale = scaled(piece, FOOT - view.free - _OVER, 760)
    wide = drawn(piece).width * scale
    one = Set(piece, min(SLIDE_WIDTH - wide + 20, 800 - wide * 0.72), scale)
    return _finished(view, [(one, "--pale")]) + bolt(
        _BOLT_LEFT, _BOLT_TOP, one.top + 70 * scale
    )


def tower_beside(view: View, left: float) -> str:
    """A tall building beside the texts, as high as the slide allows."""
    piece = view.scene.building
    scale = scaled(piece, FOOT - _BOLT_TOP - 20, SLIDE_WIDTH - left + 10)
    one = Set(piece, SLIDE_WIDTH + 6 - drawn(piece).width * scale, scale)
    small = scaled(Building.COTTAGE, FOOT - view.free - _OVER, 420)
    low = Set(Building.COTTAGE, 60, small)
    return _finished(view, [(one, "--paper"), (low, "--pale")])


__all__ = [
    "Set",
    "one_house",
    "scaled",
    "struck_house",
    "tower_beside",
    "two_houses",
]
