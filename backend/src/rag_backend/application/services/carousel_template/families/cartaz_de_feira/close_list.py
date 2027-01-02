"""The price table with four long points and a long text: everything close together."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.kit import (
    NO_CREDIT,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Place,
    Room,
    drawing,
    fit,
    floor_of,
    label_slot,
)

from .lettering import (
    MARGIN,
    SMALLEST_BOLD,
    SMALLEST_BRUSH,
    TAG_RISE,
    bold,
    brush,
    head_room,
    imprint,
    title,
    words,
)
from .points import Scale, lay_points, list_markup
from .shapes import torn_until

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_POINTS = Scale((60, 38), (42, SMALLEST_BOLD), _WIDTH, (10, 40), under=10)
_TOP, _UNDER_TITLE, _SHEET_END = 16, 28, 26
_OVER_TEXT, _UNDER_TEXT = 34, 22
_TITLE_ROOM = 200


def close_table(slide: FamilySlide) -> DrawnSlide:
    """The names and prices on yellow, and the text under them, without a photo."""
    laid = fit(slide.heading, brush(SMALLEST_BRUSH + 6), Room(_WIDTH, _TITLE_ROOM))
    text = fit(slide.body, bold(SMALLEST_BOLD), Room(_WIDTH, SLIDE_WIDTH))
    top = _TOP + head_room(laid.size, _WIDTH)
    start = top + laid.height + _UNDER_TITLE
    foot = text.height + _OVER_TEXT + _UNDER_TEXT
    points = lay_points(
        slide.points, _POINTS, floor_of(slide) - start - foot - _SHEET_END
    )
    edge = start + points.height + _SHEET_END
    under = edge + (floor_of(slide) - edge - text.height + _OVER_TEXT - _UNDER_TEXT) / 2
    markup = (
        drawing(torn_until(edge, "yellow"))
        + words(slide.body, text, Place(MARGIN, under, _WIDTH))
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + list_markup(points, Place(MARGIN, start, _WIDTH).css())
        + label_slot(MARGIN, edge - TAG_RISE)
        + imprint(slide)
    )
    fits = laid.fits and text.fits and points.fits
    return DrawnSlide(markup, "tabela", dict(NO_CREDIT), fits)


__all__ = ["close_table"]
