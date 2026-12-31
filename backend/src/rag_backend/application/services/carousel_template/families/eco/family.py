"""The family as the registry gets it: its fonts, colours, rules and drawings."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from rag_backend.application.services.carousel_template.families.kit import (
    BLACK,
    READABLE,
    WHITE,
    Brand,
    DrawnSlide,
    FamilySlide,
    SlideFamily,
    SlideKind,
    away_from,
    contrast_of,
    lighter,
    mixed,
    moved,
)
from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.domain.constants.visual_templates import TEMPLATE_ECO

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
_LIGHTEST, _NIGHT, _DAWN, _ECHO = 0.8, 0.4, 0.13, 0.72
_APART = 1.15
"""The least contrast at which two grounds are seen as two."""


def _draw(slide: FamilySlide) -> DrawnSlide:
    return _DRAWN_BY[slide.kind](slide)


def _night(hill: str, letters: Mapping[str, float]) -> str:
    """A second ground beside ``hill``: a darker one, or a lighter one of a black."""
    dark = mixed(hill, BLACK, _NIGHT)
    if contrast_of(hill, dark) >= _APART:
        return dark
    return moved(mixed(hill, WHITE, _DAWN), BLACK, away_from(letters))


def _tones(brand: Brand) -> dict[str, str]:
    """The company's own two colours as they are, and shades of them for the rest."""
    cream = lighter(brand.paper, _LIGHTEST)
    hill = moved(brand.deep, BLACK, away_from({cream: READABLE}))
    sky = moved(brand.own, WHITE, away_from({hill: 4.5}))
    return {
        "--sky": sky,
        "--hill": hill,
        "--night": _night(hill, {sky: 4.5, cream: READABLE}),
        "--echo": mixed(hill, WHITE, _ECHO),
        "--cream": cream,
        "--ink": moved(hill, BLACK, away_from({sky: READABLE})),
    }


ECO = SlideFamily(
    name=TEMPLATE_ECO,
    fonts=("Titan One", "Six Caps", "Hanken Grotesk"),
    palette=("#f7b2c4", "#7d1a14", "#4d0d0b", "#e9a3a0", "#fff3ec", "#5e110d"),
    css=(Path(__file__).parent / "template.css").read_text(encoding=ENCODING_UTF8),
    draw=_draw,
    tones=_tones,
)

__all__ = ["ECO"]
