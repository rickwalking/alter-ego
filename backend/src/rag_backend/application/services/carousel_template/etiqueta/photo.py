"""A chosen photo or a generated picture, as a paper print in the object's place."""

from __future__ import annotations

import html
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    BODY_FACE,
    text_width,
)
from rag_backend.application.services.carousel_template.look_css import credit_words
from rag_backend.application.services.carousel_template.moved_parts import drawn_look
from rag_backend.application.services.carousel_template.picture_css import (
    picture_rules,
)
from rag_backend.domain.constants.carousel import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import SlideLook

_LEFT, _WIDTH = 84, 912
_EDGE, _CREDIT_EDGE = 24, 58
_LEAST_HEIGHT = 240
_CREDIT_SIZES = (24, 22, 20, 18, 16)
_FIT = 0.94
_TURNS = (-1.4, 1.2)
_PLACE = ".print-photo"
_GENERATED = SHARED_IMAGES_DIR_NAME + "/slide_{}.jpg"

PICTURE_ATTRIBUTE = "data-picture"
PICTURE_SHOWN, PICTURE_MISSING, PICTURE_PUT_ASIDE = "shown", "missing", "drawn"
"""What a slide that is to show a picture does: show it, lack it, or show the drawing
because a person preferred it."""

PHOTO_RULES = """
.print{position:absolute;--px:1px}
.print svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.print-photo{position:absolute;overflow:hidden}
.print-photo img{display:block;width:100%;height:100%}
.print-photo img{object-fit:cover;object-position:50% 25%}
"""
"""What a page with a photo needs besides; any other page stays as it was."""


@dataclass(frozen=True)
class PrintedPhoto:
    """The file of a photo, its credit when it is one of others, and its turn."""

    file: str
    credit: str = ""
    turn: float = 0


def slide_photo(
    slide: Mapping[str, object], number: int, language: str
) -> PrintedPhoto | None:
    """The photo a person chose for the slide; None when it keeps its drawing."""
    look = drawn_look(slide)
    if look is None or look.picture_file is None:
        return None
    credit = look.shown_credit
    words = "" if credit is None else credit_words(credit, language)
    return PrintedPhoto(look.picture_file, words, _TURNS[number % len(_TURNS)])


def generated_photo(
    project: CarouselProject, slide: Mapping[str, object], number: int
) -> PrintedPhoto | None:
    """The picture generated for the slide; None until there is one.

    Nor for a slide whose drawing a person preferred.
    """
    look = drawn_look(slide)
    name = _GENERATED.format(number)
    if look is not None and look.hides_picture:
        return None
    if not project.output_dir or not (Path(project.output_dir) / name).is_file():
        return None
    return PrintedPhoto(name, turn=_TURNS[number % len(_TURNS)])


def picture_mark(slide: Mapping[str, object], photo: PrintedPhoto | None) -> str:
    """The attribute of a slide that is to show a picture."""
    look = drawn_look(slide)
    found = PICTURE_MISSING if photo is None else PICTURE_SHOWN
    if look is not None and look.hides_picture:
        found = PICTURE_PUT_ASIDE
    return f' {PICTURE_ATTRIBUTE}="{found}"'


def photo_style(
    name: str, look: SlideLook | None, photo: PrintedPhoto | None = None
) -> str:
    """The stylesheet of the photo's place, light and filter on the slide ``name``."""
    if look is None or look.backdrop is None:
        return ""
    if look.picture_file is None and photo is None:
        return ""
    rules = picture_rules(name, (_PLACE,), look.backdrop)
    return f"<style>\n{rules}</style>" if rules else ""


def _credit(words: str, height: float) -> str:
    """The credit on the lower edge of the print, in the largest size that fits.

    One too long for the smallest size is drawn narrower: it is never cut off.
    """
    room = _WIDTH - 2 * _EDGE
    widths = {size: text_width(words, BODY_FACE, size) for size in _CREDIT_SIZES}
    size = next((s for s, width in widths.items() if width <= room * _FIT), None)
    fit = (
        f'data-fit="{room}"'
        if size
        else f'textLength="{room}" lengthAdjust="spacingAndGlyphs"'
    )
    return (
        f'<text {fit} x="{_EDGE}" y="{height - 21:.0f}" '
        f'font-size="{size or _CREDIT_SIZES[-1]}" font-weight="500">'
        f"{html.escape(words)}</text>"
    )


def photo_print(photo: PrintedPhoto, room: tuple[float, float]) -> str:
    """The print between the heights ``room``, with a wider edge for a credit."""
    top, bottom = room
    height = max(_LEAST_HEIGHT, bottom - top)
    edge = _CREDIT_EDGE if photo.credit else _EDGE
    credit = _credit(photo.credit, height) if photo.credit else ""
    return (
        f'<div class="print" data-art style="left:{_LEFT}px;top:{top:.0f}px;'
        f'width:{_WIDTH}px;height:{height:.0f}px;rotate:{photo.turn}deg">'
        f'<svg viewBox="0 0 {_WIDTH} {height:.0f}" aria-hidden="true">'
        f'<path class="paper" filter="url(#cut)" d="M0 0H{_WIDTH}V{height:.0f}H0z"/>'
        f"{credit}</svg>"
        f'<div class="print-photo" style="left:{_EDGE}px;top:{_EDGE}px;'
        f'width:{_WIDTH - 2 * _EDGE}px;height:{height - _EDGE - edge:.0f}px">'
        f'<img src="{html.escape(photo.file)}" alt=""/></div></div>'
    )


__all__ = [
    "PHOTO_RULES",
    "PICTURE_ATTRIBUTE",
    "PICTURE_MISSING",
    "PrintedPhoto",
    "generated_photo",
    "photo_print",
    "photo_style",
    "picture_mark",
    "slide_photo",
]
