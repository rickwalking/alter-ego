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
from rag_backend.application.services.carousel_template.cover_credit import (
    cover_photo_credit,
)
from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
)
from rag_backend.application.services.carousel_template.families.brand import (
    brand_css,
    brand_of,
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
    credit_line,
    look_style,
    styled_markup,
)
from rag_backend.application.services.carousel_template.moved_parts import drawn_look
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import SlideLook
from rag_backend.domain.slide_additions import ADDED_KEY, added_words
from rag_backend.domain.slide_fonts import FamilyName, font_address

UNFIT_ATTRIBUTE = "data-unfit"
"""On a slide with a text that is too long even at its smallest size."""

PHOTO_ATTRIBUTE = "data-art"
"""On a slide without a picture of its own, where the editor offers a photo."""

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


def _own_css(family: SlideFamily, project: CarouselProject) -> str:
    """The family's rules, and after them its colours where a company has others."""
    brand = brand_of(project)
    return family.css if brand is None else family.css + brand_css(family.tones(brand))


def _added_css(family: SlideFamily, slides: Sequence[SlideDict]) -> str:
    """The reading font of the family, for the texts a person added."""
    if not any(added_words(slide.get(ADDED_KEY)) for slide in slides):
        return ""
    return f'\n.added-item{{font-family:"{family.fonts[-1]}",sans-serif}}'


def _variables(drawn: DrawnSlide) -> str:
    rules = ";".join(f"{name}:{value}" for name, value in drawn.variables.items())
    return f' style="{html.escape(rules, quote=True)}"' if rules else ""


def _slide_html(slide: SlideDict, drawn: DrawnSlide, read: FamilySlide) -> str:
    """One slide with what a person changed about it."""
    number, look = int(slide["number"]), drawn_look(slide)
    marked = f' {LOOK_ATTRIBUTE}="{number}"' if look else ""
    marked += "" if drawn.fits else f" {UNFIT_ATTRIBUTE}"
    marked += f" {PHOTO_ATTRIBUTE}" if read.photo_only else ""
    inner = styled_markup(drawn.markup, look, read.language)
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


def _with_photo_credit(
    drawn: DrawnSlide, deck: FamilyDeck, slide: SlideDict
) -> DrawnSlide:
    """The slide with the author of a photo that was found for it."""
    credit = credit_line(cover_photo_credit(deck.project, slide), deck.language)
    return replace(drawn, markup=drawn.markup + credit)


def _font_link(name: FamilyName) -> str:
    address = html.escape(font_address(name), quote=True)
    return f'<link href="{address}" rel="stylesheet">'


def render_family_deck(family: SlideFamily, deck: FamilyDeck) -> str:
    """The page of ``deck`` as ``family`` draws it."""
    read = family_slides(deck.project, deck.slides, deck.language)
    drawn = (
        _with_photo_credit(
            family.draw(_without_credit(each, drawn_look(slide))), deck, slide
        )
        for slide, each in zip(deck.slides, read, strict=True)
    )
    slides = "\n".join(map(_slide_html, deck.slides, drawn, read))
    title = html.escape(deck.project.title or deck.project.topic)
    rules = _SHARED_CSS + _own_css(family, deck.project)
    rules += _added_css(family, deck.slides)
    fonts = "\n".join(_font_link(name) for name in family.fonts)
    return (
        f'<!DOCTYPE html>\n<html lang="{html.escape(deck.language)}" '
        f'data-family="{family.name}">\n<head>\n<meta charset="UTF-8">\n'
        f"<title>{title}</title>\n{fonts}\n"
        f"<style>{rules}</style>\n</head>\n<body>\n"
        f"{slides}\n</body>\n</html>"
    )


__all__ = ["PHOTO_ATTRIBUTE", "UNFIT_ATTRIBUTE", "FamilyDeck", "render_family_deck"]
