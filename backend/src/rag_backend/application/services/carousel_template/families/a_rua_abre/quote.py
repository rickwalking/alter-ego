"""Somebody's words, painted on the dark glass of a shop."""

from __future__ import annotations

import html
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Quote,
    Room,
    SetText,
    first_that_fits,
    fit,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Stand,
    Street,
    drawn,
    placed,
)

from .front import OPENING_GAP, Box, inked, inner, opening, panel, sign_over
from .lettering import painted, plain
from .scene import Parts, shop
from .street import FOOT

_LEFT, _WIDE = 126, 828
_GAP = 26
_CAT_ROOM = 210
_EASY = 60
"""The words are this large before a cat gets any of their room."""


def _said(text: str, look: Look, place: Place) -> str:
    """Words that are never edited, just as they were said."""
    own = Place(place.left, place.top, place.width).css()
    return (
        f'<{look.tag} class="{look.name}" data-block data-room="{place.height:.0f}" '
        f'style="{own};font-size:{look.size}px">{html.escape(text)}</{look.tag}>'
    )


def _words(quote: Quote, top: float, tall: float) -> tuple[str, SetText, SetText]:
    """The quote and who said it, in the middle of ``tall`` pixels."""
    author = fit(quote.author, plain(44), Room(_WIDE, 120))
    spoken = f"“{quote.words}”" if quote.words else ""
    left = tall - author.height - _GAP
    words = fit(spoken, painted(112, 38), Room(_WIDE, left))
    start = top + max(0.0, (left - words.height) / 2)
    markup = ""
    if spoken:
        place = Place(_LEFT, start, _WIDE, words.height)
        markup = _said(spoken, Look("blockquote", "sign quoted", words.size), place)
    if quote.author:
        place = Place(_LEFT, start + words.height + _GAP, _WIDE, author.height)
        markup += _said(quote.author, Look("p", "plain author", author.size), place)
    return inked(markup, "deep"), words, author


def _cat(foot: float) -> str:
    """A cat on the sill of the window."""
    found = drawn(Street.CAT)
    return placed(Street.CAT, Stand(930 - found.width, foot, 0.9))


def _window(slide: FamilySlide, top: float, first: float) -> tuple[str, str]:
    """The dark glass with its sill, and what lies on a photo from ``first`` down."""
    sill = panel(Box(40, FOOT - 24, 1040, FOOT + 18), "plate edge-line thin", 1)
    if not slide.picture:
        return opening(slide, top, "deep"), sill
    dark = panel(Box(78, first, 1002, FOOT - 4), "deep")
    return opening(slide, top, "night"), dark + sill


def _on_glass(slide: FamilySlide, below: float) -> DrawnSlide:
    """The words over ``below`` pixels for a cat or for a photo."""
    sign = sign_over(slide, Room(220, 460), reading=42)
    top = sign.end + OPENING_GAP
    begin = inner(top).top
    first = begin + (below if slide.picture else 0) + 6
    texts, words, author = _words(
        slide.quote or Quote(""), first + 30, FOOT - begin - 74 - below
    )
    wall, front = _window(slide, top, first)
    has_cat = below > 0 and not slide.picture
    is_large = words.size >= _EASY or not has_cat
    parts = Parts(
        top,
        sign.shapes() + wall,
        front + (_cat(FOOT - 22) if has_cat else ""),
        sign.texts() + texts,
        sign.fits and words.fits and author.fits and is_large,
        first,
    )
    return shop(slide, "vidro-pintado", parts)


def draw_quote(slide: FamilySlide) -> DrawnSlide:
    """The words of somebody else."""
    rooms = (330, 200, 110, 0) if slide.picture else (_CAT_ROOM, 0)
    ways = [partial(_on_glass, below=below) for below in rooms]
    return first_that_fits(slide, ways)


__all__ = ["draw_quote"]
