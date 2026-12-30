"""The family as the registry gets it: its fonts, colours, rules and drawings."""

from __future__ import annotations

from pathlib import Path

from rag_backend.application.services.carousel_template.families.kit import (
    READABLE,
    WHITE,
    Brand,
    DrawnSlide,
    FamilySlide,
    SlideFamily,
    SlideKind,
    away_from,
    darker,
    lighter,
    mixed,
    moved,
)
from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.domain.constants.visual_templates import TEMPLATE_LEGENDA_DE_FILME

from .closing import draw_closing
from .cover import draw_cover
from .lists import draw_points
from .numbers import draw_numbers
from .quote import draw_quote
from .texts import draw_text

_DRAWN_BY = {
    SlideKind.COVER: draw_cover,
    SlideKind.TEXT: draw_text,
    SlideKind.POINTS: draw_points,
    SlideKind.NUMBERS: draw_numbers,
    SlideKind.QUOTE: draw_quote,
    SlideKind.CLOSING: draw_closing,
}


def _draw(slide: FamilySlide) -> DrawnSlide:
    return _DRAWN_BY[slide.kind](slide)


_SHADE, _LIGHTEST_PHOTO = "0.8", "#3e3d3c"
"""How dark a photo is made for a company, and what is left of a white one."""


def _tones(brand: Brand) -> dict[str, str]:
    """The night of the film in the deep colour, and subtitles in the loud one.

    A photo is made darker than the family does: not every colour is as light as its
    yellow.
    """
    night = darker(brand.deep, 0.012)
    return {
        "--black": night,
        "--cream": lighter(brand.paper, 0.8),
        "--yellow": moved(brand.accent, WHITE, away_from({_LIGHTEST_PHOTO: READABLE})),
        "--dark": mixed(night, WHITE, 0.1),
        "--shade": _SHADE,
    }


LEGENDA_DE_FILME = SlideFamily(
    name=TEMPLATE_LEGENDA_DE_FILME,
    fonts=("League Gothic", "Cabin"),
    palette=("#0d0c0b", "#f6efe2", "#ffe04a", "#26221d"),
    css=(Path(__file__).parent / "template.css").read_text(encoding=ENCODING_UTF8),
    draw=_draw,
    tones=_tones,
)

__all__ = ["LEGENDA_DE_FILME"]
