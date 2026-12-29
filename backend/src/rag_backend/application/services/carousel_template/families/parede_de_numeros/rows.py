"""The items of a list, all at one size: rows between rules, or bars that grow."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.blocks import (
    ItemSizes,
    Place,
    listed,
)
from rag_backend.application.services.carousel_template.families.contract import Point
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
)

from .lettering import SMALLEST_DISPLAY, SMALLEST_PLAIN, display, plain

_STEPS = 24
_SMALLEST_TITLE = 44
_ENDLESS = 10_000.0


@dataclass(frozen=True)
class Shape:
    """How the items lie: the largest sizes, the width of each and what is around it.

    ``beside`` is the width of a title that stands left of its text instead of over it.
    ``pads`` are the least and the most that stays free in an item.
    """

    name: str
    sizes: tuple[int, int]
    widths: tuple[float, ...]
    pads: tuple[int, int]
    beside: float = 0
    gap: int = 0
    inset: int = 0


@dataclass(frozen=True)
class _Item:
    point: Point
    title: SetText
    body: SetText
    width: float
    height: float

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits


@dataclass(frozen=True)
class Rows:
    """The items at their sizes."""

    shape: Shape
    items: tuple[_Item, ...]
    fits: bool

    @property
    def height(self) -> float:
        """The whole list."""
        between = self.shape.gap * max(0, len(self.items) - 1)
        return sum(each.height for each in self.items) + between

    def markup(self, left: float, top: float) -> str:
        """The list, with its last item in the colour that counts."""
        name = f"{self.shape.name} beside" if self.shape.beside else self.shape.name
        place = Place(left, top, max(self.shape.widths)).css()
        return (
            f'<div class="points {name}" data-block '
            f'data-room="{self.height:.0f}" style="{place};gap:{self.shape.gap}px;'
            f'--first:{self.shape.beside:.0f}px">'
            + "".join(_drawn(each) for each in self.items)
            + "</div>"
        )


def _drawn(item: _Item) -> str:
    large = " data-large" if item.title.size >= SMALLEST_DISPLAY else ""
    sizes = ItemSizes(item.title.size, item.body.size)
    return (
        f'<div class="feature-item"{large} '
        f'style="width:{item.width:.0f}px;height:{item.height:.0f}px">'
        f"{listed(item.point, sizes, {})}</div>"
    )


def _laid(point: Point, width: float, how: tuple[Shape, float]) -> _Item:
    """An item at ``part`` of the way from the largest sizes to the smallest."""
    shape, part = how
    head, body = (
        round(most - (most - least) * part)
        for most, least in zip(
            shape.sizes, (_SMALLEST_TITLE, SMALLEST_PLAIN), strict=True
        )
    )
    inner = width - shape.inset
    first = shape.beside or inner
    rest = inner - shape.beside if point.title else inner
    title = fit(point.title, display(head, head), Room(first - 20, _ENDLESS))
    text = fit(point.body, plain(body, body), Room(rest, _ENDLESS))
    taken = title.height + text.height
    if shape.beside:
        taken = max(title.height, text.height)
    return _Item(point, title, text, width, taken + shape.pads[0])


def lay_rows(points: Sequence[Point], shape: Shape, room: float) -> Rows:
    """The items at the largest sizes that fit ``room``, and the rest of it in them."""
    placed = [
        *zip(points, shape.widths[len(shape.widths) - len(points) :], strict=True)
    ]
    for step in range(_STEPS + 1):
        how = (shape, step / _STEPS)
        items = tuple(_laid(point, width, how) for point, width in placed)
        rows = Rows(shape, items, all(each.fits for each in items))
        if rows.fits and rows.height <= room:
            break
    else:
        return replace(rows, fits=False)
    spare = (room - rows.height) / max(1, len(items))
    more = min(spare, shape.pads[1] - shape.pads[0])
    return replace(
        rows, items=tuple(replace(each, height=each.height + more) for each in items)
    )


def least_rows(points: Sequence[Point], shape: Shape) -> float:
    """What the list takes at its smallest."""
    return lay_rows(points, shape, 0).height


__all__ = ["Rows", "Shape", "lay_rows", "least_rows"]
