"""What both ways to draw a list have: the title over it, and its points."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_WIDTH,
    ItemSizes,
    Place,
    listed,
)
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
    Point,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
    fit_in_one_of,
)

from .lettering import MARGIN, gothic, plain, title, words

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_TITLES = ((170, 330), (120, 240), (84, 210))
"""The largest size of the title and its room; a long text makes it smaller."""


@dataclass(frozen=True)
class Head:
    """The title and the text over a list."""

    title: SetText
    body: SetText
    top: float

    @property
    def end(self) -> float:
        under = self.top + self.title.height + 24
        return under + (self.body.height + 30 if self.body.lines else 6)

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits

    def drawn(self, slide: FamilySlide) -> str:
        """Both, from ``top`` down."""
        under = self.top + self.title.height + 24
        return title(slide.heading, self.title, Place(MARGIN, self.top, _WIDTH)) + (
            words(slide.body, self.body, Place(MARGIN, under, _WIDTH))
        )


def lay_head(slide: FamilySlide, top: float, least: float) -> Head:
    """The largest title at which the text leaves the list ``least`` pixels."""
    for largest, tall in _TITLES if slide.body else _TITLES[:1]:
        laid = fit(slide.heading, gothic(largest), Room(_WIDTH, tall))
        most = floor_of(slide) - least - top - laid.height - 54
        rooms = [Room(_WIDTH, min(220, most)), Room(_WIDTH, most)]
        body = fit_in_one_of(slide.body, plain(46), rooms)
        if body.fits:
            break
    return Head(laid, body, top)


@dataclass(frozen=True)
class Line:
    """A point with both of its texts at their sizes."""

    point: Point
    title: SetText
    body: SetText

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits

    @property
    def stacked(self) -> float:
        return self.title.height + self.body.height

    @property
    def beside(self) -> float:
        return max(self.title.height, self.body.height)

    def drawn(self, height: float, between: str = "") -> str:
        """The point in a box of its own."""
        sizes = ItemSizes(self.title.size, self.body.size)
        has_both = bool(self.point.title and self.point.body)
        inside = listed(self.point, sizes, {"between": between if has_both else ""})
        return f'<div class="feature-item" style="height:{height:.0f}px">{inside}</div>'


__all__ = ["Head", "Line", "lay_head"]
