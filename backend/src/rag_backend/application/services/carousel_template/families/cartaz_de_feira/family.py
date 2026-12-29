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
from rag_backend.domain.constants.visual_templates import TEMPLATE_CARTAZ_DE_FEIRA

from .closing import draw_closing
from .contents import draw_text
from .cover import draw_cover
from .figures import draw_numbers, draw_quote
from .lists import draw_points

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


CARTAZ_DE_FEIRA = SlideFamily(
    name=TEMPLATE_CARTAZ_DE_FEIRA,
    fonts=("Knewave", "Baloo 2"),
    palette=("#ffd21f", "#d3201a", "#0f6b3c", "#fff3c9", "#23180f"),
    css=(Path(__file__).parent / "template.css").read_text(encoding=ENCODING_UTF8),
    draw=_draw,
)

__all__ = ["CARTAZ_DE_FEIRA"]
