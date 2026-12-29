"""The slides of numbers and of quoted words."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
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
    DrawnSlide,
    FamilySlide,
    Point,
    Quote,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    SetText,
    fit,
)

from .lettering import (
    HIGH_TAG,
    LOW_CREDIT,
    MARGIN,
    TAG_RISE,
    bold,
    brush,
    head_room,
    title,
    words,
)
from .shapes import torn, torn_until

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_VALUE_WIDTH, _VALUE_GAP = 470, 76
_SAID_WIDTH = _WIDTH - _VALUE_WIDTH - _VALUE_GAP
_LEAST_PHOTO, _PRICE_GAP = 230, 34
_MARK = "\N{LEFT DOUBLE QUOTATION MARK}"
_MARK_ROOM = 178


@dataclass(frozen=True)
class _Price:
    """A number at its size with what it counts."""

    value: SetText
    label: SetText
    detail: SetText

    @property
    def height(self) -> float:
        return max(self.value.height, self.label.height + self.detail.height)


def _priced(point: Point, height: float) -> _Price:
    said = Room(_SAID_WIDTH, height * 0.62)
    return _Price(
        fit(point.title, brush(230), Room(_VALUE_WIDTH, height)),
        fit(point.body, bold(52, 32), said),
        fit(point.detail, bold(36, 26), Room(_SAID_WIDTH, height * 0.38)),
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


def _prices(slide: FamilySlide, start: float) -> tuple[str, float]:
    """The numbers from ``start`` down, and where they end."""
    count = max(1, len(slide.points))
    room = SLIDE_HEIGHT - start - (_LEAST_PHOTO if slide.picture else 110) - 60
    each = (room - _PRICE_GAP * (count - 1)) / count
    prices = [_priced(point, min(each, 260)) for point in slide.points]
    taken = sum(price.height for price in prices)
    gap = min(90, (room - taken) / max(1, count - 1))
    height = taken + gap * (count - 1)
    cards = "".join(map(_price, slide.points, prices))
    markup = (
        f'<div class="prices" data-block data-room="{height:.0f}" '
        f'style="{Place(MARGIN, start, _WIDTH).css()};gap:{gap:.0f}px">{cards}</div>'
    )
    return markup, start + height


def draw_numbers(slide: FamilySlide) -> DrawnSlide:
    """The numbers as the prices of a market stall."""
    laid = fit(slide.heading, brush(140), Room(_WIDTH, 260))
    text = fit(slide.body, bold(44), Room(_WIDTH, 190))
    top = 40 + head_room(laid.size, _WIDTH)
    under = top + laid.height + 26
    prices, end = _prices(slide, under + 26 + (text.height + 26 if text.lines else 0))
    edge = end + 50
    photo = Place(0, edge - 30, SLIDE_WIDTH, SLIDE_HEIGHT - edge + 30)
    markup = (
        picture_block(slide.picture, photo)
        + drawing(torn_until(edge, "yellow"))
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + words(slide.body, text, Place(MARGIN, under, _WIDTH))
        + prices
        + label_slot(MARGIN, edge - TAG_RISE)
    )
    return DrawnSlide(markup, "precos", credit_place(0, LOW_CREDIT, 620))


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


def _said(slide: FamilySlide, quote: Quote) -> _Said:
    """The quote as large as the other texts and the photo leave it."""
    rest = _Said(
        fit(slide.heading, brush(112), Room(_WIDTH, 240)),
        fit("", bold(36), Room(_WIDTH, 0)),
        fit(quote.author, bold(44, 32), Room(_WIDTH, 100)),
        fit(slide.body, bold(40), Room(_WIDTH, 170)),
    )
    least = 300 if slide.picture else 0
    room = SLIDE_HEIGHT - least - rest.head - _MARK_ROOM - rest.under - 60
    size = bold(100 if slide.picture else 128, 36)
    return replace(rest, words=fit(quote.words, size, Room(_WIDTH, room)))


def _quote_sheet(top: float, start: float) -> str:
    """The red sheet, with its mark over the words that begin at ``start``."""
    return drawing(
        f'{torn(top, "red")}<text class="brush yellow" x="{MARGIN - 12}" '
        f'y="{start + 190:.0f}" font-size="430">{_MARK}</text>'
    )


def draw_quote(slide: FamilySlide) -> DrawnSlide:
    """Somebody else's words, exactly as they were said, on a red sheet."""
    quote = slide.quote or Quote("")
    said = _said(slide, quote)
    start = SLIDE_HEIGHT - said.under - said.words.height
    edge = start - _MARK_ROOM - said.head - 40
    if slide.picture is None:
        start -= (start - _MARK_ROOM - said.head) / 2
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
    )
    return DrawnSlide(markup, "aspas")


__all__ = ["draw_numbers", "draw_quote"]
