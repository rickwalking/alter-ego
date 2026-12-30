"""The cover: a large photo, a torn yellow sheet with the title, a red strip below."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_WIDTH,
    Place,
    drawing,
    label_slot,
    picture_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
)

from .lettering import (
    HIGH_TAG,
    MARGIN,
    bold,
    brush,
    head_room,
    imprint,
    title,
    words,
)
from .shapes import (
    Burst,
    arrow,
    burst,
    torn,
)

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_TITLE_WIDTH = 958
_LEAST_PHOTO = 520
_STRIP_PAD, _EMPTY_STRIP = 38, 84
_BELOW_TITLE = 58
_SEAL = 142


@dataclass(frozen=True)
class _Strip:
    """The red strip at the foot, with the subtitle and the line under it."""

    body: SetText
    extra: SetText
    top: float

    @property
    def extra_top(self) -> float:
        """Where the second line starts."""
        return self.top + _STRIP_PAD + self.body.height + (12 if self.body.lines else 0)


def _strip(slide: FamilySlide) -> _Strip:
    body = fit(slide.body, bold(50), Room(_WIDTH, 220))
    extra = fit(slide.extra, bold(38), Room(_WIDTH, 90))
    text = body.height + extra.height + (12 if body.lines and extra.lines else 0)
    height = text + 2 * _STRIP_PAD if text else _EMPTY_STRIP
    return _Strip(body, extra, floor_of(slide) - height)


def _strip_texts(slide: FamilySlide, strip: _Strip) -> str:
    return words(
        slide.body, strip.body, Place(MARGIN, strip.top + _STRIP_PAD, _WIDTH)
    ) + words(slide.extra, strip.extra, Place(MARGIN, strip.extra_top, _WIDTH))


def _pictured(slide: FamilySlide, strip: _Strip) -> tuple[str, bool]:
    """The photo as tall as the title leaves it."""
    room = strip.top - _BELOW_TITLE - _LEAST_PHOTO - 80
    laid = fit(slide.heading, brush(174), Room(_TITLE_WIDTH, room))
    top = strip.top - _BELOW_TITLE - laid.height
    edge = top - head_room(laid.size, _TITLE_WIDTH) - 6
    seal = Burst(SLIDE_WIDTH - 190, edge - _SEAL * 0.88, _SEAL, _SEAL)
    shapes = torn(edge, "yellow") + torn(strip.top, "red", 2) + burst(seal, "red")
    markup = (
        picture_block(slide.picture, Place(0, 0, SLIDE_WIDTH, edge + 40))
        + drawing(shapes + arrow(seal.left, seal.top, "yellow"))
        + title(slide.heading, laid, Place(MARGIN, top, _TITLE_WIDTH))
    )
    return markup, laid.fits


def _plain(slide: FamilySlide, strip: _Strip) -> tuple[str, bool]:
    """Without a photo the title is the price in a burst that fills the poster."""
    middle = strip.top / 2 + 10
    star = Burst(SLIDE_WIDTH / 2, middle, 640, strip.top * 0.6, 20)
    laid = fit(slide.heading, brush(230), Room(760, strip.top * 0.6))
    top = middle - laid.height / 2 + 18
    markup = drawing(burst(star, "yellow") + torn(strip.top, "red", 2)) + title(
        slide.heading, laid, Place((SLIDE_WIDTH - 760) / 2, top, 760)
    )
    return markup, laid.fits


def draw_cover(slide: FamilySlide) -> DrawnSlide:
    """The first slide."""
    strip = _strip(slide)
    drawn, fits = (_pictured if slide.picture else _plain)(slide, strip)
    markup = (
        drawn
        + _strip_texts(slide, strip)
        + label_slot(MARGIN, HIGH_TAG)
        + imprint(slide)
    )
    name = "capa" if slide.picture else "capa-preco"
    return DrawnSlide(markup, name, fits=fits and strip.body.fits and strip.extra.fits)


__all__ = ["draw_cover"]
