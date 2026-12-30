"""The slides with a list: a table between rules, or bars that grow over the photo."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Place,
    credit_place,
    picture_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
    low_credit,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
    fit_in_one_of,
)

from .chart import Chart, columns
from .lettering import MARGIN, TOP, display, note, plain, tag, title, words
from .rows import Shape, lay_rows, least_rows

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_TABLE = Shape("table", (92, 48), (_WIDTH,) * 4, (32, 130), beside=430)
_STACKED = Shape("table", (84, 46), (_WIDTH,) * 4, (32, 96))
_BARS = Shape("bars", (92, 46), (760, 860, 960, 1060), (36, 78), gap=12, inset=100)
_TITLES = ((158, 300), (110, 210), (84, 170))
"""The largest size of the title and its room; a long text makes it smaller."""

_CHART, _FOOT = 250, 76
_CREDIT = 136

Way = Callable[[FamilySlide], DrawnSlide]


@dataclass(frozen=True)
class _Head:
    """The title and the text over a list, and how much the list has under them."""

    title: SetText
    body: SetText
    end: float

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits

    def drawn(self, slide: FamilySlide) -> str:
        """Both, from the top of the slide."""
        under = TOP + self.title.height + 26
        return title(slide.heading, self.title, Place(MARGIN, TOP, _WIDTH)) + words(
            slide.body, self.body, Place(MARGIN, under, _WIDTH)
        )


def _head(slide: FamilySlide, least: float, foot: float) -> _Head:
    """The largest title at which the text and a list of ``least`` height still fit."""
    for largest, tall in _TITLES if slide.body else _TITLES[:1]:
        laid = fit(slide.heading, display(largest), Room(_WIDTH, tall))
        under = TOP + laid.height + 26
        most = floor_of(slide) - foot - under - least - 36
        body = fit_in_one_of(
            slide.body, plain(46), [Room(_WIDTH, min(230, most)), Room(_WIDTH, most)]
        )
        end = under + (body.height + 36 if body.lines else 14)
        if body.fits:
            break
    return _Head(laid, body, end)


def _table(slide: FamilySlide, shape: Shape, foot: int) -> DrawnSlide:
    """The list between rules, over ``foot`` pixels of columns."""
    base = floor_of(slide)
    head = _head(slide, least_rows(slide.points, shape), foot)
    rows = lay_rows(slide.points, shape, base - foot - head.end)
    shown, cut = "", {}
    end = head.end + rows.height
    if foot > _FOOT:
        chart = Chart(base, base - end - 40)
        shown, cut = columns(chart, slide.picture, ("mint", "hot"))
    markup = (
        shown
        + head.drawn(slide)
        + rows.markup(MARGIN, head.end)
        + tag(slide, over_credit=foot > _FOOT)
        + note(slide)
    )
    credit = credit_place(0, low_credit(slide), 620) if shown else dict(NO_CREDIT)
    return DrawnSlide(markup, "tabela", credit | cut, head.fits and rows.fits)


def _bars(slide: FamilySlide) -> DrawnSlide:
    """Bars from the side, one longer than the other, over the photo."""
    base = floor_of(slide)
    foot = _CREDIT if slide.picture else _FOOT
    head = _head(slide, least_rows(slide.points, _BARS) + 34, foot)
    start = head.end + (34 if slide.picture else 0)
    rows = lay_rows(slide.points, _BARS, base - foot - start)
    photo = Place(0, head.end, SLIDE_WIDTH, base - head.end)
    markup = (
        picture_block(slide.picture, photo)
        + head.drawn(slide)
        + rows.markup(0, base - foot - rows.height)
        + tag(slide, over_credit=slide.picture is not None)
        + note(slide)
    )
    credit = credit_place(0, low_credit(slide), 620) if slide.picture else {}
    return DrawnSlide(markup, "barras", credit, head.fits and rows.fits)


def _tables(slide: FamilySlide) -> list[Way]:
    feet = (_CHART, _FOOT) if slide.picture else (_FOOT,)
    return [
        lambda own, shape=shape, foot=foot: _table(own, shape, foot)
        for foot in feet
        for shape in (_TABLE, _STACKED)
    ]


def draw_points(slide: FamilySlide) -> DrawnSlide:
    """A slide with a list of three or four items."""
    first: list[Way] = [_bars] if slide.turn % 2 else []
    return first_that_fits(slide, [*first, *_tables(slide)])


__all__ = ["draw_points"]
