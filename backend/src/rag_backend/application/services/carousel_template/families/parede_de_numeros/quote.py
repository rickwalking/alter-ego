"""The words of somebody else, beside a tall photo."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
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
    first_that_fits,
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

from .lettering import MARGIN, TOP, display, note, plain, title, words

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_SIDE = 330
_LEAST_WORDS = 72
_AROUND_LINE = 170
"""What the line under the words and the room around it take."""


@dataclass(frozen=True)
class _Said:
    """The words, who said them and the text under both, in their column."""

    left: int
    start: float
    words: SetText
    author: SetText
    body: SetText

    @property
    def width(self) -> int:
        return SLIDE_WIDTH - MARGIN - self.left

    @property
    def line(self) -> float:
        """Where the line under the words is drawn."""
        return self.start + self.words.height + 40

    @property
    def fits(self) -> bool:
        return self.words.fits and self.author.fits and self.body.fits

    def drawn(self, slide: FamilySlide, quote: Quote) -> str:
        """The words over the line, their author and the text under it."""
        under = self.line + 26
        own = Place(self.left, self.start, self.width, self.words.height)
        end = SLIDE_WIDTH - MARGIN
        return (
            drawing(f'<path class="rule" d="M{self.left} {self.line:.0f} H{end}"/>')
            + text_block(quote.words, Look("p", "figure quoted", self.words.size), own)
            + words(quote.author, self.author, Place(self.left, under, self.width))
            + words(
                slide.body,
                self.body,
                Place(self.left, under + self.author.height + 30, self.width),
            )
        )


def _said(slide: FamilySlide, quote: Quote, top: tuple[int, float]) -> _Said:
    """The texts of the column that starts at ``top``, its left and its height."""
    left, start = top
    width = SLIDE_WIDTH - MARGIN - left
    author = fit(quote.author, plain(42), Room(width, 110))
    room = floor_of(slide) - start - author.height - _AROUND_LINE
    small = display(_LEAST_WORDS, _LEAST_WORDS)
    least = fit(quote.words, small, Room(width, room)).height
    rooms = [Room(width, tall) for tall in (170, room - least - 40)]
    body = fit_in_one_of(slide.body, plain(42), rooms)
    taken = body.height + 40 if body.lines else 0
    said = fit(quote.words, display(190, _LEAST_WORDS), Room(width, room - taken))
    return _Said(left, start, said, author, body)


def _quoted(slide: FamilySlide) -> DrawnSlide:
    """The words beside a column with the photo, and who said them under a line."""
    quote, side = slide.quote or Quote(""), _SIDE if slide.picture else 0
    left = MARGIN + side
    laid = fit(slide.heading, display(84), Room(_WIDTH - side, 260))
    start = TOP + 10 + (laid.height + 44 if laid.lines else 0)
    said = _said(slide, quote, (left, start))
    markup = (
        picture_block(slide.picture, Place(0, 0, side - 10, floor_of(slide)))
        + title(slide.heading, laid, Place(left, TOP, _WIDTH - side))
        + said.drawn(slide, quote)
        + label_slot(left, floor_of(slide) - 62)
        + note(slide)
    )
    credit = (
        credit_place(0, floor_of(slide) - 90, side - 10) if side else dict(NO_CREDIT)
    )
    return DrawnSlide(markup, "fala", credit, laid.fits and said.fits)


def _bare(slide: FamilySlide) -> DrawnSlide:
    """The words over all of the slide, where they need the place of the photo."""
    return _quoted(replace(slide, picture=None))


def draw_quote(slide: FamilySlide) -> DrawnSlide:
    """Somebody else's words, exactly as they were said."""
    return first_that_fits(slide, (_quoted, _bare))


__all__ = ["draw_quote"]
