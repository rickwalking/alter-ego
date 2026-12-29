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
from rag_backend.domain.constants.visual_templates import TEMPLATE_PAREDE_DE_NUMEROS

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


PAREDE_DE_NUMEROS = SlideFamily(
    name=TEMPLATE_PAREDE_DE_NUMEROS,
    fonts=("Big Shoulders Display", "Familjen Grotesk"),
    palette=("#0b3d2b", "#b9f0c4", "#ff5a1f", "#fff6ea", "#062619"),
    css=(Path(__file__).parent / "template.css").read_text(encoding=ENCODING_UTF8),
    draw=_draw,
)

__all__ = ["PAREDE_DE_NUMEROS"]
