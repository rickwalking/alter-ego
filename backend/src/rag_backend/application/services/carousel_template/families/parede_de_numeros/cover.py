"""The first slide: the title as large as it can be over the columns of the deck."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Place,
    credit_place,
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
)

from .chart import Chart, column_share, columns
from .lettering import MARGIN, TOP, display, note, plain, tag, title, words

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_NARROW = 620
_GAP, _CLEAR = 30, 44
"""What stays free between two texts, and between a text and a column."""

_LEAST_CHART, _TALL_CHART = 170, 430


@dataclass(frozen=True)
class _Said:
    """The texts of the cover at their sizes, in a column ``width`` wide."""

    title: SetText
    body: SetText
    extra: SetText
    width: float

    @property
    def under_title(self) -> float:
        return TOP + self.title.height

    @property
    def end(self) -> float:
        """Where the last text ends."""
        own = (self.body, self.extra)
        return self.under_title + sum(_GAP + each.height for each in own if each.lines)

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits and self.extra.fits

    def drawn(self, slide: FamilySlide) -> str:
        """The texts, one under the other."""
        under = self.under_title + _GAP
        last = under + (self.body.height + _GAP if self.body.lines else 0)
        return (
            title(slide.heading, self.title, Place(MARGIN, TOP, _WIDTH))
            + words(slide.body, self.body, Place(MARGIN, under, self.width))
            + words(slide.extra, self.extra, Place(MARGIN, last, self.width))
        )


def _said(slide: FamilySlide, width: float) -> _Said:
    return _Said(
        fit(slide.heading, display(480), Room(_WIDTH, 560)),
        fit(slide.body, plain(58), Room(width, 300)),
        fit(slide.extra, plain(40), Room(width, 100)),
        width,
    )


def _finished(slide: FamilySlide, said: _Said, chart: Chart) -> DrawnSlide:
    shown, shape = columns(chart, slide.picture, ("mint", "hot"))
    credit = credit_place(0, low_credit(slide), 620) if slide.picture else NO_CREDIT
    markup = shown + said.drawn(slide) + tag(slide, over_credit=True) + note(slide)
    fits = said.fits and chart.height >= _LEAST_CHART
    return DrawnSlide(markup, "placar", credit | shape, fits)


def _beside(slide: FamilySlide) -> DrawnSlide:
    """The columns rise beside the text, up to the title."""
    said, base = _said(slide, _NARROW), floor_of(slide)
    free = base - said.end - _CLEAR
    height = min(
        base - said.under_title - _CLEAR, free / column_share(MARGIN + _NARROW)
    )
    drawn = _finished(slide, said, Chart(base, height))
    return replace(drawn, fits=drawn.fits and height >= _TALL_CHART)


def _over(slide: FamilySlide) -> DrawnSlide:
    """The columns under all of the texts."""
    said, base = _said(slide, _WIDTH), floor_of(slide)
    return _finished(slide, said, Chart(base, base - said.end - _CLEAR))


def draw_cover(slide: FamilySlide) -> DrawnSlide:
    """The first slide."""
    return first_that_fits(slide, (_beside, _over))


__all__ = ["draw_cover"]
