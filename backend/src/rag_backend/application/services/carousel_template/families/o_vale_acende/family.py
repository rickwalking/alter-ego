"""The family as the registry gets it: its fonts, colours, rules and drawings."""

from __future__ import annotations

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
    lighter,
    mixed,
    moved,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    SCENERY_CSS,
)
from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.domain.constants.visual_templates import TEMPLATE_O_VALE_ACENDE

from .closing import draw_closing
from .lists import draw_points
from .numbers import draw_numbers
from .quote import draw_quote
from .texts import draw_cover, draw_text

_DRAWN_BY = {
    SlideKind.COVER: draw_cover,
    SlideKind.TEXT: draw_text,
    SlideKind.POINTS: draw_points,
    SlideKind.NUMBERS: draw_numbers,
    SlideKind.QUOTE: draw_quote,
    SlideKind.CLOSING: draw_closing,
}
_NIGHT_SHARE = 0.4
_HILL_FROM_NIGHT, _WALL_FROM_SKY, _WALLS_APART, _ROOF_FROM_SKY = 1.22, 1.3, 1.3, 2.4
"""The least contrast at which two shapes beside each other are still two."""


def _draw(slide: FamilySlide) -> DrawnSlide:
    return _DRAWN_BY[slide.kind](slide)


def _darks(brand: Brand, paper: str) -> tuple[str, str]:
    """The night and the hills in front of it.

    The hills are the company's dark colour just as it is. Where that is almost black it
    becomes the night, and the hills are a lighter one.
    """
    deep = moved(brand.deep, BLACK, away_from({paper: READABLE}))
    night = mixed(deep, BLACK, _NIGHT_SHARE)
    if away_from({night: _HILL_FROM_NIGHT})(deep):
        return night, deep
    return deep, moved(deep, WHITE, away_from({deep: _HILL_FROM_NIGHT * 1.15}))


def _paper(brand: Brand) -> str:
    """The light walls: whiter where that saves the company's dark colour a change."""
    paper, is_read = lighter(brand.paper, 0.86), away_from({brand.deep: READABLE})
    return moved(paper, WHITE, is_read) if is_read(WHITE) else paper


def _sun(brand: Brand, night: str, paper: str) -> str:
    """The loud colour as the company has it, if walls and roofs stand out on it."""
    is_seen = away_from({paper: _WALL_FROM_SKY, night: _ROOF_FROM_SKY})
    offered = (brand.accent, brand.bright, brand.pale)
    found = next((each for each in offered if is_seen(each)), None)
    return found or moved(brand.accent, mixed(night, WHITE, 0.6), is_seen)


def _tones(brand: Brand) -> dict[str, str]:
    """The valley in the colours of a company, each as it is wherever it can be read."""
    paper = _paper(brand)
    night, deep = _darks(brand, paper)
    sun = _sun(brand, night, paper)
    pale = moved(brand.pale, deep, away_from({paper: _WALLS_APART}))
    dark = {night: READABLE, deep: READABLE}
    return {
        "--night": night,
        "--deep": deep,
        "--sun": sun,
        "--pale": moved(pale, WHITE, away_from({night: READABLE})),
        "--paper": paper,
        "--on-sun": _ink(deep, night, sun),
        "--on-paper": _ink(deep, night, paper),
        "--glow": moved(sun, WHITE, away_from(dark)),
    }


def _ink(deep: str, night: str, ground: str) -> str:
    """The dark that is read on ``ground``: that of the hills, or a darker one."""
    is_read = away_from({ground: READABLE})
    return deep if is_read(deep) else moved(night, BLACK, is_read)


O_VALE_ACENDE = SlideFamily(
    name=TEMPLATE_O_VALE_ACENDE,
    fonts=("Fraunces", "Atkinson Hyperlegible"),
    palette=("#0c2430", "#17455a", "#ff8a6b", "#c3dcd9", "#fff4e4"),
    css=(Path(__file__).parent / "template.css").read_text(encoding=ENCODING_UTF8)
    + SCENERY_CSS,
    draw=_draw,
    tones=_tones,
)

__all__ = ["O_VALE_ACENDE"]
