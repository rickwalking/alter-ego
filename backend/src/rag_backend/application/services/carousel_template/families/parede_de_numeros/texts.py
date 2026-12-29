"""The slides with a title and a text, in three compositions that take turns."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Place,
    credit_place,
    drawing,
    label_slot,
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
    fit_in_one_of,
)

from .chart import COUNT, Chart, columns, curve, curve_share, figure
from .lettering import MARGIN, TOP, display, note, plain, tag, title, words

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_RIGHT = SLIDE_WIDTH - MARGIN
_NO_ORDER = "!"
"""What stands for the number on a slide that is no part of the count."""

_CURVE_TITLE = 660
_WIDE_CREDIT = 620
_LEAST_CURVE = 330
_COLUMN_LEFT, _COLUMN_TEXT = 716, 600
_LEAST_BAND, _BARS_ROOM = 230, 250


def _sign(slide: FamilySlide) -> str:
    return _NO_ORDER if slide.order is None else str(slide.order)


def _credit(
    slide: FamilySlide, left: float = 0, foot: float | None = None
) -> dict[str, str]:
    narrow = SLIDE_WIDTH - left < _WIDE_CREDIT
    top = (low_credit(slide) if foot is None else foot - 62) - 28 * narrow
    width = min(_WIDE_CREDIT, SLIDE_WIDTH - left)
    return credit_place(left, top, width) if slide.picture else dict(NO_CREDIT)


def _curve(slide: FamilySlide) -> DrawnSlide:
    """The title over a curve that climbs beside it, and the text under its axis."""
    laid = fit(slide.heading, display(190), Room(_CURVE_TITLE, 560))
    text = fit(slide.body, plain(50), Room(_WIDTH, 290))
    base = floor_of(slide) - (text.height + 84 if text.lines else 60)
    free = base - TOP - laid.height - 30
    height = min(
        base - TOP - COUNT * 0.8 - 40,
        free / curve_share(MARGIN + _CURVE_TITLE),
    )
    chart = Chart(base, height)
    shown, shape = curve(chart, slide.picture)
    markup = (
        shown
        + figure(_sign(slide), _RIGHT, base - height - 34)
        + title(slide.heading, laid, Place(MARGIN, TOP, _CURVE_TITLE))
        + words(slide.body, text, Place(MARGIN, base + 36, _WIDTH))
        + label_slot(MARGIN, base - 124)
        + note(slide)
    )
    fits = laid.fits and text.fits and height >= _LEAST_CURVE
    credit = _credit(slide, SLIDE_WIDTH - _WIDE_CREDIT, base)
    return DrawnSlide(markup, "curva", credit | shape, fits)


def _column(slide: FamilySlide) -> DrawnSlide:
    """One column as tall as the deck has come, with its number on top."""
    base = floor_of(slide)
    laid = fit(slide.heading, display(230), Room(_COLUMN_TEXT, 640))
    text = fit(
        slide.body, plain(50), Room(_COLUMN_TEXT, base - TOP - laid.height - 130)
    )
    under = max(TOP + laid.height + 40, base - 90 - text.height)
    grown = slide.number / max(1, slide.total)
    top = base - 420 - (base - 420 - 330) * grown
    place = Place(_COLUMN_LEFT, top, SLIDE_WIDTH - _COLUMN_LEFT - MARGIN, base - top)
    solid = (
        f'<path class="hot" d="M{place.left:.0f} {top:.0f} H{_RIGHT} V{base} '
        f'H{place.left:.0f}Z"/>'
    )
    markup = (
        (picture_block(slide.picture, place) or drawing(solid))
        + figure(_sign(slide), _RIGHT, top - 30)
        + title(slide.heading, laid, Place(MARGIN, TOP, _COLUMN_TEXT))
        + words(
            slide.body,
            text,
            Place(MARGIN, under, _COLUMN_TEXT),
        )
        + tag(slide)
        + note(slide)
    )
    return DrawnSlide(
        markup, "coluna", _credit(slide, _COLUMN_LEFT), laid.fits and text.fits
    )


def _band(slide: FamilySlide) -> DrawnSlide:
    """The colours turned round: all orange, with a photo across or dark columns."""
    base = floor_of(slide)
    laid = fit(slide.heading, display(230), Room(_WIDTH, 460))
    text = fit(slide.body, plain(52), Room(_WIDTH - 230, 340))
    start = TOP + laid.height + 40
    end = base - max(text.height, COUNT * 0.72) - 100
    chart = Chart(end, end - start)
    place = Place(0, start, SLIDE_WIDTH, end - start)
    shown = picture_block(slide.picture, place)
    if not shown:
        shown, _ = columns(chart, None, ("ink", "ink"))
    markup = (
        shown
        + figure(_sign(slide), _RIGHT, end + 48 + COUNT * 0.72)
        + title(slide.heading, laid, Place(MARGIN, TOP, _WIDTH))
        + words(slide.body, text, Place(MARGIN, end + 40, _WIDTH - 230))
        + label_slot(MARGIN, start + 74)
        + note(slide)
    )
    fits = laid.fits and text.fits and chart.height >= _LEAST_BAND
    return DrawnSlide(markup, "virada", _credit(slide, 0, end), fits)


def _said(slide: FamilySlide) -> DrawnSlide:
    """A long text over all of the slide, with columns where it leaves room."""
    base = floor_of(slide)
    laid = fit(slide.heading, display(150), Room(_WIDTH, 330))
    start = TOP + laid.height + 40
    text = fit_in_one_of(
        slide.body,
        plain(52),
        [Room(_WIDTH, base - start - end) for end in (_BARS_ROOM, 80)],
    )
    free = base - start - text.height - 44
    shown, shape = "", {}
    if free >= _BARS_ROOM - 60:
        shown, shape = columns(Chart(base, free), slide.picture, ("mint", "hot"))
    markup = (
        shown
        + title(slide.heading, laid, Place(MARGIN, TOP, _WIDTH))
        + words(slide.body, text, Place(MARGIN, start, _WIDTH))
        + tag(slide, over_credit=bool(shown))
        + note(slide)
    )
    credit = _credit(slide) if shown else dict(NO_CREDIT)
    return DrawnSlide(markup, "nota", credit | shape, laid.fits and text.fits)


_TURNS = (_curve, _column, _band)


def draw_text(slide: FamilySlide) -> DrawnSlide:
    """A slide with a title and a text."""
    return first_that_fits(slide, (_TURNS[slide.turn % len(_TURNS)], _said))


__all__ = ["draw_text"]
