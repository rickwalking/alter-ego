"""The items of a list, all at the largest size at which every one of them fits."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.blocks import (
    ItemSizes,
    listed,
)
from rag_backend.application.services.carousel_template.families.contract import Point
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
    line_width,
)

from .lettering import BOLD, BRUSH, bold, brush

_STEPS = 20
_ENDLESS = 10_000.0
_ROW = 1.04
"""A row is a little taller than its title: both hands stand on one line."""

_LEADER = 90
"""The least of a dotted line between a name and its price."""

Frame = Callable[[int, int], str]
"""What is drawn before the texts of an item, from its place and its title's size."""


@dataclass(frozen=True)
class Scale:
    """The sizes a list may have, and how its items lie."""

    titles: tuple[int, int]
    bodies: tuple[int, int]
    width: float
    gaps: tuple[int, int]
    under: int = 10

    def at(self, step: int) -> tuple[int, int]:
        """The sizes of titles and bodies, from the largest to the smallest."""
        part = step / _STEPS
        title, body = (
            round(most - (most - least) * part)
            for most, least in (self.titles, self.bodies)
        )
        return title, body


@dataclass(frozen=True)
class LaidPoint:
    """An item with its texts at their sizes."""

    point: Point
    title: SetText
    body: SetText
    height: float


@dataclass(frozen=True)
class LaidPoints:
    """A list at its sizes: its items, the room between them and all of its height."""

    items: tuple[LaidPoint, ...]
    gap: float
    in_a_row: bool = False
    fits: bool = True

    @property
    def height(self) -> float:
        """The whole list, from its first line to its last."""
        return _total(self.items, self.gap)


def _total(items: tuple[LaidPoint, ...], gap: float) -> float:
    return sum(each.height for each in items) + gap * max(0, len(items) - 1)


def _at(point: Point, sizes: tuple[int, int], scale: Scale) -> LaidPoint:
    """The body under the title at these sizes, whether they fit or not."""
    room = Room(scale.width, _ENDLESS)
    title = fit(point.title, brush(sizes[0], sizes[0]), room)
    body = fit(point.body, bold(sizes[1], sizes[1]), room)
    between = scale.under if title.lines and body.lines else 0
    return LaidPoint(point, title, body, title.height + body.height + between)


def _stacked(point: Point, sizes: tuple[int, int], scale: Scale) -> LaidPoint | None:
    """The body under the title; None where a word is wider than the list."""
    laid = _at(point, sizes, scale)
    return laid if laid.title.fits and laid.body.fits else None


def _row(point: Point, sizes: tuple[int, int], scale: Scale) -> LaidPoint | None:
    """Title and body on one line, as a name and its price; None where they are long."""
    if not (point.title and point.body):
        return None
    room = Room(scale.width, _ENDLESS)
    title = fit(point.title, brush(sizes[0], sizes[0]), room)
    body = fit(point.body, bold(sizes[1], sizes[1]), room)
    long = line_width(point.title, BRUSH, title.size) + line_width(
        point.body, BOLD, body.size
    )
    if long + _LEADER > scale.width:
        return None
    return LaidPoint(point, title, body, title.height * _ROW)


def _try(points: tuple[Point, ...], scale: Scale, height: float) -> LaidPoints | None:
    """The list at the first sizes that fit ``height``, in rows where it can be."""
    for step in range(_STEPS + 1):
        for lay in (_row, _stacked):
            laid = tuple(lay(each, scale.at(step), scale) for each in points)
            items = tuple(each for each in laid if each is not None)
            if len(items) != len(points):
                continue
            free = height - _total(items, 0)
            gap = min(scale.gaps[1], free / max(1, len(items) - 1))
            if gap >= scale.gaps[0]:
                return LaidPoints(items, gap, lay is _row)
    return None


def lay_points(points: tuple[Point, ...], scale: Scale, height: float) -> LaidPoints:
    """The list in ``height``; at its smallest where even that is too tall."""
    found = _try(points, scale, height)
    if found is not None:
        return found
    items = _smallest(points, scale)
    return LaidPoints(items, scale.gaps[0], fits=False)


def _smallest(points: tuple[Point, ...], scale: Scale) -> tuple[LaidPoint, ...]:
    return tuple(_at(each, scale.at(_STEPS), scale) for each in points)


def least_height(points: tuple[Point, ...], scale: Scale) -> float:
    """What the list takes at its smallest, one item under the other."""
    return _total(_smallest(points, scale), scale.gaps[0])


def _item(at: int, laid: LaidPoint, drawn: tuple[bool, Frame]) -> str:
    in_a_row, frame = drawn
    extra = {"before": frame(at, laid.title.size)}
    if in_a_row:
        extra["between"] = '<i class="leader"></i>'
    inside = listed(laid.point, ItemSizes(laid.title.size, laid.body.size), extra)
    return f'<div class="feature-item">{inside}</div>'


def no_frame(_at: int, _size: int) -> str:
    """Nothing before the texts of an item."""
    return ""


def list_markup(laid: LaidPoints, place: str, frame: Frame = no_frame) -> str:
    """The list; ``place`` are the rules that say where it lies."""
    name = "points in-a-row" if laid.in_a_row else "points"
    items = "".join(
        _item(at, each, (laid.in_a_row, frame)) for at, each in enumerate(laid.items)
    )
    return (
        f'<div class="{name}" data-block data-room="{laid.height:.0f}" '
        f'style="{place};gap:{laid.gap:.0f}px">{items}</div>'
    )


__all__ = [
    "LaidPoints",
    "Scale",
    "lay_points",
    "least_height",
    "list_markup",
    "no_frame",
]
