"""The slides of numbers and of quoted words."""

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
    line,
    picture_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    Draw,
    DrawnSlide,
    FamilySlide,
    Point,
    Quote,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.foot import (
    floor_of,
    low_credit,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
    fit_in_one_of,
)

from .lettering import (
    HIGH_TAG,
    MARGIN,
    TAG_RISE,
    bold,
    brush,
    head_room,
    imprint,
    title,
    words,
)
from .shapes import torn, torn_until

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_VALUE_WIDTH, _VALUE_GAP = 470, 76
_SAID_WIDTH = _WIDTH - _VALUE_WIDTH - _VALUE_GAP
_LEAST_PHOTO, _PRICE_GAP = 230, 16
_LEAST_PRICE, _BARE_FOOT = 96, 70
_LABEL_SHARE = 0.62
_MARK = "\N{LEFT DOUBLE QUOTATION MARK}"
_MARK_ROOM = 178
_LEAST_WORDS = 36


@dataclass(frozen=True)
class _Price:
    """A number at its size with what it counts."""

    value: SetText
    label: SetText
    detail: SetText

    @property
    def height(self) -> float:
        return max(self.value.height, self.label.height + self.detail.height)

    @property
    def fits(self) -> bool:
        return self.value.fits and self.label.fits and self.detail.fits


def _priced(point: Point, height: float) -> _Price:
    said = Room(_SAID_WIDTH, height * (_LABEL_SHARE if point.detail else 1))
    value = replace(brush(230), wrap=False)
    return _Price(
        fit(point.title, value, Room(_VALUE_WIDTH, height)),
        fit(point.body, bold(52), said),
        fit(point.detail, bold(38), Room(_SAID_WIDTH, height * (1 - _LABEL_SHARE))),
    )


def _price(point: Point, laid: _Price) -> str:
    return (
        f'<div class="stat-card" style="height:{laid.height:.0f}px">'
        f"{line(point.title, Look('div', 'brush value', laid.value.size))}"
        f'<i class="leader"></i><div class="said">'
        f"{line(point.body, Look('div', 'bold', laid.label.size))}"
        f"{line(point.detail, Look('div', 'bold detail', laid.detail.size))}"
        "</div></div>"
    )


def _prices(slide: FamilySlide, start: float) -> tuple[str, float, bool]:
    """The numbers from ``start`` down, where they end and whether they fit."""
    count = max(1, len(slide.points))
    room = (
        floor_of(slide) - start - (_LEAST_PHOTO if slide.picture else _BARE_FOOT) - 60
    )
    each = (room - _PRICE_GAP * (count - 1)) / count
    prices = [_priced(point, min(each, 260)) for point in slide.points]
    taken = sum(price.height for price in prices)
    gap = min(90.0, (room - taken) / max(1, count - 1))
    height = taken + gap * (count - 1)
    cards = "".join(map(_price, slide.points, prices))
    markup = (
        f'<div class="prices" data-block data-room="{height:.0f}" '
        f'style="{Place(MARGIN, start, _WIDTH).css()};gap:{gap:.0f}px">{cards}</div>'
    )
    fits = all(price.fits for price in prices) and gap >= _PRICE_GAP - 1
    return markup, start + height, fits


def _over_prices(slide: FamilySlide, start: float) -> SetText:
    """The text over the numbers, as tall as the smallest prices leave it."""
    least = _LEAST_PHOTO if slide.picture else _BARE_FOOT
    taken = start + 52 + least + 60 + _LEAST_PRICE * len(slide.points)
    rooms = [Room(_WIDTH, height) for height in (190, floor_of(slide) - taken)]
    return fit_in_one_of(slide.body, bold(44), rooms)


def _numbers(slide: FamilySlide) -> DrawnSlide:
    laid = fit(slide.heading, brush(140), Room(_WIDTH, 260))
    top = 40 + head_room(laid.size, _WIDTH)
    under = top + laid.height + 26
    text = _over_prices(slide, under)
    start = under + 26 + (text.height + 26 if text.lines else 0)
    prices, end, fits = _prices(slide, start)
    edge = end + 50
    photo = Place(0, edge - 30, SLIDE_WIDTH, floor_of(slide) - edge + 30)
    markup = (
        picture_block(slide.picture, photo)
        + drawing(torn_until(edge, "yellow"))
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + words(slide.body, text, Place(MARGIN, under, _WIDTH))
        + prices
        + label_slot(MARGIN, edge - TAG_RISE)
        + imprint(slide)
    )
    credit = credit_place(0, low_credit(slide), 620) if slide.picture else NO_CREDIT
    return DrawnSlide(markup, "precos", credit, fits and laid.fits and text.fits)


def _bare(draw: Draw) -> Draw:
    """``draw`` without the photo, where the texts need its place."""

    def drawn(slide: FamilySlide) -> DrawnSlide:
        return draw(replace(slide, picture=None))

    return drawn


def draw_numbers(slide: FamilySlide) -> DrawnSlide:
    """The numbers as the prices of a market stall."""
    return first_that_fits(slide, (_numbers, _bare(_numbers)))


@dataclass(frozen=True)
class _Said:
    """The texts of a quote at their sizes."""

    title: SetText
    words: SetText
    author: SetText
    body: SetText

    @property
    def head(self) -> float:
        """The title with what it needs free above it."""
        if not self.title.lines:
            return 0
        return head_room(self.title.size, _WIDTH) + self.title.height

    @property
    def under(self) -> float:
        """What follows the words, down to the end of the slide."""
        body = self.body.height + 30 if self.body.lines else 0
        return self.author.height + body + 90

    @property
    def fits(self) -> bool:
        return all(
            each.fits for each in (self.title, self.words, self.author, self.body)
        )


def _said(slide: FamilySlide, quote: Quote) -> _Said:
    """The quote as large as the other texts and the photo leave it."""
    empty = fit("", bold(36), Room(_WIDTH, 0))
    rest = _Said(
        fit(slide.heading, brush(112), Room(_WIDTH, 240)),
        empty,
        fit(quote.author, bold(44), Room(_WIDTH, 100)),
        empty,
    )
    least = 300 if slide.picture else 0
    free = floor_of(slide) - least - rest.head - _MARK_ROOM - rest.under - 60
    shortest = fit(quote.words, bold(_LEAST_WORDS, _LEAST_WORDS), Room(_WIDTH, free))
    rooms = [Room(_WIDTH, tall) for tall in (170, free - shortest.height - 30)]
    rest = replace(rest, body=fit_in_one_of(slide.body, bold(40), rooms))
    room = floor_of(slide) - least - rest.head - _MARK_ROOM - rest.under - 60
    size = bold(100 if slide.picture else 128, _LEAST_WORDS)
    return replace(rest, words=fit(quote.words, size, Room(_WIDTH, room)))


def _quote_sheet(top: float, start: float) -> str:
    """The red sheet, with its mark over the words that begin at ``start``."""
    return drawing(
        f'{torn(top, "red")}<text class="brush yellow" x="{MARGIN - 12}" '
        f'y="{start + 190:.0f}" font-size="430">{_MARK}</text>'
    )


def _quote(slide: FamilySlide) -> DrawnSlide:
    quote = slide.quote or Quote("")
    said = _said(slide, quote)
    start = floor_of(slide) - said.under - said.words.height
    edge = start - _MARK_ROOM - said.head - 40
    if slide.picture is None:
        start -= max(0, start - _MARK_ROOM - said.head) / 2
        edge = -60
    title_top = start - _MARK_ROOM - said.title.height
    foot = start + said.words.height + 22
    under = foot + said.author.height + 30
    markup = (
        picture_block(slide.picture, Place(0, 0, SLIDE_WIDTH, edge + 40))
        + _quote_sheet(edge, start)
        + title(slide.heading, said.title, Place(MARGIN, title_top, _WIDTH))
        + words(quote.words, said.words, Place(MARGIN, start, _WIDTH))
        + words(quote.author, said.author, Place(MARGIN, foot, _WIDTH))
        + words(slide.body, said.body, Place(MARGIN, under, _WIDTH))
        + label_slot(MARGIN, HIGH_TAG if slide.picture else 14)
        + imprint(slide)
    )
    credit = {} if slide.picture else NO_CREDIT
    return DrawnSlide(markup, "aspas", credit, said.fits)


def draw_quote(slide: FamilySlide) -> DrawnSlide:
    """Somebody else's words, exactly as they were said, on a red sheet."""
    return first_that_fits(slide, (_quote, _bare(_quote)))


__all__ = ["draw_numbers", "draw_quote"]
