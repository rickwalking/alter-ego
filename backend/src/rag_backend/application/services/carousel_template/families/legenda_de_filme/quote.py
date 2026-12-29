"""The words of somebody else, spoken over the whole photo by night."""

from __future__ import annotations

from dataclasses import replace

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    Look,
    Place,
    credit_place,
    drawing,
    label_slot,
    picture_block,
    text_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    Quote,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
    fit_in_one_of,
)

from .lettering import MARGIN, gothic, note, plain, title, words

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_HEAD, _FOOT, _GAP = 90, 70, 34
_LEAST_WORDS = 48


def _spoken(slide: FamilySlide, quote: Quote) -> tuple[list[SetText], bool]:
    """Title, words, author and text at their sizes, and whether all of them fit."""
    room = floor_of(slide) - _HEAD - _FOOT
    laid = fit(slide.heading, gothic(110), Room(_WIDTH, 230))
    author = fit(quote.author, plain(46), Room(_WIDTH, 120))
    left = room - laid.height - author.height - 3 * _GAP
    small = plain(_LEAST_WORDS, _LEAST_WORDS)
    least = fit(quote.words, small, Room(_WIDTH, left)).height
    rooms = [Room(_WIDTH, tall) for tall in (170, left - least)]
    body = fit_in_one_of(slide.body, plain(42), rooms)
    said = fit(quote.words, plain(112, _LEAST_WORDS), Room(_WIDTH, left - body.height))
    texts = [laid, said, author, body]
    return texts, all(each.fits for each in texts)


def draw_quote(slide: FamilySlide) -> DrawnSlide:
    """Somebody else's words, exactly as they were said."""
    quote = slide.quote or Quote("")
    (laid, said, author, body), fits = _spoken(slide, quote)
    taken = sum(each.height + _GAP for each in (laid, said, author, body) if each.lines)
    top = max(_HEAD, _HEAD + (floor_of(slide) - _HEAD - _FOOT - taken + _GAP) / 2)
    start = top + (laid.height + _GAP if laid.lines else 0)
    under = start + said.height + _GAP
    whole = Place(0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
    markup = (
        (picture_block(replace(slide.picture), whole, "night") if slide.picture else "")
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + text_block(
            quote.words,
            Look("p", "plain quoted", said.size),
            Place(MARGIN, start, _WIDTH, said.height),
        )
        + text_block(
            quote.author,
            Look("p", "plain author", author.size),
            Place(MARGIN, under, _WIDTH, author.height),
        )
        + words(slide.body, body, Place(MARGIN, under + author.height + _GAP, _WIDTH))
        + label_slot(SLIDE_WIDTH / 2, 0)
        + note(slide)
    )
    if slide.picture is None:
        markup = drawing('<rect class="dark" width="1080" height="1350"/>') + markup
    return DrawnSlide(markup, "fala", credit_place(0, 0, 520), fits)


__all__ = ["draw_quote"]
