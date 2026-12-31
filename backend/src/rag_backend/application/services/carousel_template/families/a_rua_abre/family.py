"""The family as the registry gets it: its fonts, colours, rules and drawings."""

from __future__ import annotations

from pathlib import Path

from rag_backend.application.services.carousel_template.families.kit import (
    BLACK,
    READABLE,
    READABLE_LARGE,
    WHITE,
    Brand,
    DrawnSlide,
    FamilySlide,
    SlideFamily,
    SlideKind,
    away_from,
    lighter,
    mixed,
    moved,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    SCENERY_CSS,
)
from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.domain.constants.visual_templates import TEMPLATE_A_RUA_ABRE

from .closing import draw_closing
from .cover import draw_cover
from .lists import draw_points
from .numbers import draw_numbers
from .quote import draw_quote
from .texts import draw_text
from .wares import WARES_CSS

_DRAWN_BY = {
    SlideKind.COVER: draw_cover,
    SlideKind.TEXT: draw_text,
    SlideKind.POINTS: draw_points,
    SlideKind.NUMBERS: draw_numbers,
    SlideKind.QUOTE: draw_quote,
    SlideKind.CLOSING: draw_closing,
}
_SHADOW = 0.4
_FROM_PAPER, _FROM_NIGHT, _PALE_FROM_PAPER = 1.3, 2.4, 1.25
"""The least contrast at which two flat shapes beside each other are still two."""


def _draw(slide: FamilySlide) -> DrawnSlide:
    return _DRAWN_BY[slide.kind](slide)


def _ink(deep: str, ground: str) -> str:
    """The company's dark colour, or a darker one, as it is read on ``ground``."""
    return moved(deep, BLACK, away_from({ground: READABLE}))


def _loud(brand: Brand, night: str, paper: str) -> str:
    """The loud colour as the company has it, if it stands out from the others."""
    is_seen = away_from({paper: _FROM_PAPER, night: _FROM_NIGHT})
    offered = (brand.accent, brand.bright, brand.pale)
    found = next((each for each in offered if is_seen(each)), None)
    return found or moved(brand.accent, mixed(night, WHITE, 0.6), is_seen)


def _paper(brand: Brand) -> str:
    """The light ground, white enough to read the dark colour as the company has it."""
    paper, is_read = lighter(brand.paper, 0.86), away_from({brand.deep: READABLE})
    return moved(paper, WHITE, is_read) if is_read(WHITE) else paper


def _tones(brand: Brand) -> dict[str, str]:
    """The street in the colours of a company, each as it is wherever it can be."""
    paper = _paper(brand)
    deep = moved(brand.deep, BLACK, away_from({paper: READABLE}))
    night = mixed(deep, BLACK, _SHADOW)
    sun = _loud(brand, night, paper)
    plate = moved(sun, WHITE, away_from({BLACK: READABLE + 0.4}))
    pale = moved(brand.pale, deep, away_from({paper: _PALE_FROM_PAPER}))
    pale = moved(pale, WHITE, away_from({night: READABLE}))
    return {
        "--night": night,
        "--deep": deep,
        "--line": moved(deep, BLACK, away_from({sun: READABLE_LARGE})),
        "--sun": sun,
        "--plate": plate,
        "--pale": pale,
        "--paper": paper,
        "--on_sun": _ink(deep, plate),
        "--on_plate": _ink(deep, plate),
        "--on_pale": _ink(deep, pale),
        "--on_paper": _ink(deep, paper),
        "--glow": moved(sun, WHITE, away_from({deep: READABLE})),
    }


A_RUA_ABRE = SlideFamily(
    name=TEMPLATE_A_RUA_ABRE,
    fonts=("Lilita One", "Gochi Hand", "Barlow"),
    palette=("#141f4d", "#22357f", "#ff8fa8", "#c8daf0", "#fff6e8"),
    css=(Path(__file__).parent / "template.css").read_text(encoding=ENCODING_UTF8)
    + SCENERY_CSS
    + WARES_CSS,
    draw=_draw,
    tones=_tones,
)

__all__ = ["A_RUA_ABRE"]
