"""The first slide: the poster of the film."""

from __future__ import annotations

from dataclasses import replace

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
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
    fit,
)

from .film import REEL, reel
from .lettering import (
    MARGIN,
    TOP,
    fit_spoken,
    gothic,
    note,
    spoken,
    tag,
    title,
)

_FOOT = 150
_TITLE = 0.52
"""How much of the slide the title may take."""


def _poster(slide: FamilySlide) -> DrawnSlide:
    """The title over the photo, and the subtitle at its foot."""
    side = MARGIN if slide.picture else REEL + 10
    width, end = SLIDE_WIDTH - 2 * side, floor_of(slide) - _FOOT
    extra = fit_spoken(slide.extra, 40, Room(width, 110))
    said = fit_spoken(slide.body, 60, Room(width, 330))
    low = end - extra.height
    start = low - said.height - (14 if extra.lines else 0)
    most = min(SLIDE_HEIGHT * _TITLE, start - TOP - 24)
    laid = fit(slide.heading, gothic(400), Room(width, most))
    top = TOP
    if slide.picture is None:
        top = max(TOP, (start - laid.height) / 2)
    markup = (
        (picture_block(slide.picture, Place(0, 0, SLIDE_WIDTH, SLIDE_HEIGHT), "night"))
        + ("" if slide.picture else reel(floor_of(slide)))
        + title(slide.heading, laid, Place(side, top, width))
        + spoken(slide.body, said, Place(side, start, width))
        + spoken(slide.extra, extra, Place(side, low, width))
        + tag(low_credit(slide) - 128)
        + note(slide)
    )
    fits = laid.fits and said.fits and extra.fits
    return DrawnSlide(markup, "cartaz", credit_place(0, low_credit(slide), 620), fits)


def _bare(slide: FamilySlide) -> DrawnSlide:
    return _poster(replace(slide, picture=None))


def draw_cover(slide: FamilySlide) -> DrawnSlide:
    """The first slide."""
    return first_that_fits(slide, (_poster, _bare))


__all__ = ["draw_cover"]
