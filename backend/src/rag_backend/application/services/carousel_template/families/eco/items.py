"""The items of a list or of numbers, all of them at one size."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    ItemSizes,
    Place,
    Point,
    Room,
    SetText,
    fit,
    line_width,
    listed,
)

from .lettering import FAT, PLAIN, SMALLEST_PLAIN, fat, plain

_STEPS = 24
_ENDLESS = 10_000.0
_SMALLEST_TITLE = 38
_UNEVEN = 1.04


@dataclass(frozen=True)
class Shape:
    """How the items lie: their width, their largest sizes and what is free in each.

    ``grows`` gives every item more of the free room than the one before it.
    """

    name: str
    left: float
    width: float
    sizes: tuple[int, int] = (76, 44)
    pad: int = 30
    most: int = 110
    grows: bool = False


@dataclass(frozen=True)
class Item:
    """A point at its sizes, and how tall its place is."""

    point: Point
    title: SetText
    body: SetText
    height: float

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits


@dataclass(frozen=True)
class Items:
    """The whole list."""

    shape: Shape
    items: tuple[Item, ...]
    fits: bool

    @property
    def height(self) -> float:
        return sum(each.height for each in self.items)

    @property
    def right(self) -> float:
        """Where the longest line may end."""
        inner = self.shape.width
        longest = max(
            (
                min(inner, line_width(text, face, laid.size) * _UNEVEN)
                for each in self.items
                for text, face, laid in (
                    (each.point.title, FAT, each.title),
                    (each.point.body, PLAIN, each.body),
                )
            ),
            default=inner,
        )
        return self.shape.left + longest

    def tops(self, top: float) -> list[float]:
        """Where each item starts in a list that starts at ``top``."""
        found = [top]
        for each in self.items:
            found.append(found[-1] + each.height)
        return found[:-1]

    def markup(self, top: float) -> str:
        """The list from ``top`` down."""
        place = Place(self.shape.left, top, self.shape.width).css()
        return (
            f'<div class="points {self.shape.name}" data-block '
            f'data-room="{self.height:.0f}" style="{place}">'
            + "".join(
                f'<div class="feature-item" style="height:{each.height:.0f}px">'
                f"{listed(each.point, ItemSizes(each.title.size, each.body.size), {})}"
                "</div>"
                for each in self.items
            )
            + "</div>"
        )


def _laid(point: Point, shape: Shape, part: float) -> Item:
    """A point at ``part`` of the way from the largest sizes to the smallest."""
    head, body = (
        round(most - (most - least) * part)
        for most, least in zip(
            shape.sizes, (_SMALLEST_TITLE, SMALLEST_PLAIN), strict=True
        )
    )
    room = Room(shape.width, _ENDLESS)
    laid = fit(point.title, fat(head, head), room)
    text = fit(point.body, plain(body, body), room)
    return Item(point, laid, text, laid.height + text.height + shape.pad)


def lay_items(points: Sequence[Point], shape: Shape, room: float) -> Items:
    """The items at the largest sizes that fit ``room``, with the rest of it in them."""
    for step in range(_STEPS + 1):
        items = tuple(_laid(point, shape, step / _STEPS) for point in points)
        found = Items(shape, items, all(each.fits for each in items))
        if found.fits and found.height <= room:
            break
    else:
        return replace(found, fits=not points)
    shares = [turn + 1 if shape.grows else 1 for turn, _ in enumerate(items)]
    spare = room - found.height
    grown = tuple(
        replace(item, height=item.height + min(spare * share / sum(shares), shape.most))
        for item, share in zip(items, shares, strict=True)
    )
    return replace(found, items=grown)


def least_items(points: Sequence[Point], shape: Shape) -> float:
    """What the list takes at its smallest."""
    return lay_items(points, shape, 0).height


__all__ = ["Item", "Items", "Shape", "lay_items", "least_items"]
