"""The whole page of a carousel drawn by a design family.

Each slide is the same ``ig-slide-inner`` element the editor and the export know, at the
size of the file, so what a person changes there works for every family.
"""

from __future__ import annotations

import html
from collections.abc import Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.added_parts import added_markup
from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    SlideFamily,
)
from rag_backend.application.services.carousel_template.families.reading import (
    family_slides,
)
from rag_backend.application.services.carousel_template.look_css import (
    LOOK_ATTRIBUTE,
    look_style,
    styled_markup,
)
from rag_backend.application.services.carousel_template.moved_parts import drawn_look
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import SlideLook
from rag_backend.domain.slide_fonts import FamilyName, font_address

UNFIT_ATTRIBUTE = "data-unfit"
"""On a slide with a text that is too long even at its smallest size."""

_SHARED_CSS = f"""
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:{SLIDE_WIDTH}px;font-synthesis:none}}
.ig-slide-inner{{position:relative;width:{SLIDE_WIDTH}px;height:{SLIDE_HEIGHT}px;
  overflow:hidden;isolation:isolate}}
.ig-slide-inner.ig-slide-inner{{--px:1px}}
.shapes{{position:absolute;inset:0;width:100%;height:100%;display:block}}
[data-block],.place,.tag{{position:absolute;transform-origin:0 0}}
.tag{{z-index:4;font-family:Arial,sans-serif}}
[data-block] strong,.item-title strong,.item-body strong{{font-weight:inherit}}
.slide-artwork{{position:absolute;inset:0;overflow:hidden}}
.slide-artwork img{{width:100%;height:100%;object-fit:cover;object-position:50% 45%;
  display:block}}
.slide-artwork .slide-presentation{{position:absolute;inset:0;z-index:0}}
[data-whole] .slide-artwork img{{object-fit:contain}}
.ig-slide-inner .look-credit{{display:var(--credit-show,block)}}
.ig-slide-inner .look-credit,.cover-card-credit{{position:absolute;z-index:3;right:auto;
  left:var(--credit-left,0);top:var(--credit-top,0);max-width:var(--credit-width,620px);
  padding:5px 14px;background:rgba(0,0,0,.72);color:#fff;
  font:400 20px/1.25 Arial,sans-serif;
  white-space:normal;writing-mode:horizontal-tb;transform:none}}
.cover-card-credit{{left:0;top:0}}
@media (min-width:2000px){{body{{width:{SLIDE_WIDTH * 2}px}}.ig-slide-inner{{zoom:2}}}}
"""


@dataclass(frozen=True)
class FamilyDeck:
    """A carousel to draw: its project, its slides and their language."""

    project: CarouselProject
    slides: Sequence[SlideDict]
    language: str


def _variables(drawn: DrawnSlide) -> str:
    rules = ";".join(f"{name}:{value}" for name, value in drawn.variables.items())
    return f' style="{html.escape(rules, quote=True)}"' if rules else ""


def _slide_html(slide: SlideDict, drawn: DrawnSlide, language: str) -> str:
    """One slide with what a person changed about it."""
    number, look = int(slide["number"]), drawn_look(slide)
    marked = f' {LOOK_ATTRIBUTE}="{number}"' if look else ""
    marked += "" if drawn.fits else f" {UNFIT_ATTRIBUTE}"
    inner = styled_markup(drawn.markup, look, language)
    inner += added_markup(slide, sized=True)
    return (
        f'<div class="ig-post">{look_style(number, look, None)}<div class="ig-slide">'
        f'<div class="ig-slide-inner"{marked} data-composition="{drawn.composition}"'
        f"{_variables(drawn)}>{inner}</div></div></div>"
    )


def _without_credit(slide: FamilySlide, look: SlideLook | None) -> FamilySlide:
    """The slide without the author of its own picture, where another one is shown."""
    if look is None or slide.picture is None:
        return slide
    if look.picture_file is None and not look.hides_picture:
        return slide
    return replace(slide, picture=replace(slide.picture, credit=""))


def _font_link(name: FamilyName) -> str:
    address = html.escape(font_address(name), quote=True)
    return f'<link href="{address}" rel="stylesheet">'


def render_family_deck(family: SlideFamily, deck: FamilyDeck) -> str:
    """The page of ``deck`` as ``family`` draws it."""
    read = family_slides(deck.project, deck.slides, deck.language)
    slides = "\n".join(
        _slide_html(
            slide, family.draw(_without_credit(each, drawn_look(slide))), deck.language
        )
        for slide, each in zip(deck.slides, read, strict=True)
    )
    title = html.escape(deck.project.title or deck.project.topic)
    fonts = "\n".join(_font_link(name) for name in family.fonts)
    return (
        f'<!DOCTYPE html>\n<html lang="{html.escape(deck.language)}" '
        f'data-family="{family.name}">\n<head>\n<meta charset="UTF-8">\n'
        f"<title>{title}</title>\n{fonts}\n"
        f"<style>{_SHARED_CSS}{family.css}</style>\n</head>\n<body>\n"
        f"{slides}\n</body>\n</html>"
    )


__all__ = ["UNFIT_ATTRIBUTE", "FamilyDeck", "render_family_deck"]
