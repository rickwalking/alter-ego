"""The family as the registry gets it: its fonts, colours, rules and drawings."""

from __future__ import annotations

from pathlib import Path

from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    SlideFamily,
    SlideKind,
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


LEGENDA_DE_FILME = SlideFamily(
    name=TEMPLATE_LEGENDA_DE_FILME,
    fonts=("League Gothic", "Cabin"),
    palette=("#0d0c0b", "#f6efe2", "#ffe04a", "#26221d"),
    css=(Path(__file__).parent / "template.css").read_text(encoding=ENCODING_UTF8),
    draw=_draw,
)

__all__ = ["LEGENDA_DE_FILME"]
