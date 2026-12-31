"""The words of somebody else, in the sky, and who said them on the hill."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    DrawnSlide,
    FamilySlide,
    Place,
    Quote,
    Room,
    SetText,
    first_that_fits,
    fit,
    fit_in_one_of,
)

from .lettering import MARGIN, TOP, WIDTH, Setting, fat, note, plain, tag, words
from .quoting import quoted
from .ridge import Gap, deepest, level_ridge, shallowest
from .scene import Lens, bare, foot_of, sinking

_GAP, _CLEAR = 30, 40
_LARGEST = 150
_PHOTO = 250


@dataclass(frozen=True)
class _Around:
    """What stands over the words, and at the foot who said them and a text."""

    heading: SetText
    author: SetText
    body: SetText
    foot: float

    @property
    def start(self) -> float:
        """Where the words start."""
        return TOP + (self.heading.height + _GAP if self.heading.lines else 0)

    @property
    def fits(self) -> bool:
        return self.heading.fits and self.author.fits and self.body.fits

    @property
    def under(self) -> float:
        """Where the text under the author starts."""
        return self.foot - self.body.height

    @property
    def top(self) -> float:
        between = _GAP / 2 if self.author.lines and self.body.lines else 0
        return self.under - between - self.author.height

    def drawn(self, slide: FamilySlide, quote: Quote) -> str:
        """All of them."""
        top = Setting(self.heading, Place(MARGIN, TOP, WIDTH), "plain title")
        place = Place(MARGIN, self.top, WIDTH)
        author = Setting(self.author, place, "plain words low author")
        return (
            top.drawn(slide.heading, "h2")
            + author.drawn(quote.author, "p")
            + words(slide.body, self.body, Place(MARGIN, self.under, WIDTH))
        )


def _around(slide: FamilySlide, quote: Quote) -> _Around:
    largest = 48 if slide.body else 64
    return _Around(
        fit(slide.heading, plain(48), Room(WIDTH, 130)),
        fit(quote.author, plain(largest), Room(WIDTH, 160)),
        fit(slide.body, plain(42), Room(WIDTH, 470)),
        foot_of(slide),
    )


def _said(quote: Quote, start: float, end: tuple[float, int]) -> tuple[SetText, float]:
    """The words at the largest size over the line, and how low it can lie.

    ``end`` is where they have to end, and the number of the slide.
    """
    most, number = end
    lows = [min(most, each(number)) for each in (shallowest, deepest)]
    rooms = [Room(WIDTH, low - start - _CLEAR) for low in lows]
    said = fit_in_one_of(quote.words, fat(_LARGEST), rooms)
    return said, lows[0] if said.height <= rooms[0].height else lows[1]


def _voice(photo: int, slide: FamilySlide) -> DrawnSlide:
    """The words as large as the sky, and under the line their author."""
    quote = slide.quote or Quote("")
    quote = replace(quote, words=quoted(quote.words))
    around = _around(slide, quote)
    foot = around.top - _CLEAR
    said, low = _said(quote, around.start, (foot - photo, slide.number))
    end = around.start + said.height
    ridge = level_ridge(
        slide.number, Gap(end + 14, foot, middle=max(low, end + _CLEAR))
    )
    if photo:
        front = level_ridge(slide.number, Gap(low, foot + _CLEAR / 2))
        shown, variables = Lens(ridge, front).drawn(slide.picture)
    else:
        shown, variables = bare(ridge)
        shown += sinking(ridge, around.top)
    place = Place(MARGIN, around.start, WIDTH)
    shown += Setting(said, place, "fat quoted").drawn(quote.words, "p")
    markup = shown + around.drawn(slide, quote) + tag() + note(slide)
    return DrawnSlide(markup, "voz", variables, said.fits and around.fits)


def draw_quote(slide: FamilySlide) -> DrawnSlide:
    """Somebody else's words, exactly as they were said."""
    photos = (_PHOTO, 0) if slide.picture else (0,)
    return first_that_fits(slide, [partial(_voice, photo) for photo in photos])


__all__ = ["draw_quote"]
