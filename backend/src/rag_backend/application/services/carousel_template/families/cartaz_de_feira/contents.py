"""The slides that argue, in three compositions that take turns."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.blocks import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Place,
    credit_place,
    drawing,
    label_slot,
    picture_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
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
    BRUSH,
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
from .shapes import (
    Burst,
    burst,
    numeral,
    torn,
    torn_until,
)

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_NO_ORDER = "!"
"""What stands for the number on a slide that is no part of the count."""

_FIELD = 830
_SHEET, _LEAST_PHOTO = 220, 330
_BODY_WIDTHS = (390, 480, 560)
_LARGE = 46
_NUMERAL_WIDTH, _NUMERAL_SIZE = 370, 790


def _sign(slide: FamilySlide) -> str:
    return _NO_ORDER if slide.order is None else str(slide.order)


def _giant(sign: str) -> str:
    """The number that takes the left of the slide, from top to field."""
    size = min(_NUMERAL_SIZE, _NUMERAL_WIDTH / BRUSH.width(sign))
    middle = MARGIN - 20 + _NUMERAL_WIDTH / 2
    base = _FIELD / 2 + size * 0.36
    return (
        f'<text class="brush red" x="{middle:.0f}" y="{base:.0f}" '
        f'font-size="{size:.0f}" text-anchor="middle">{sign}</text>'
    )


def _beside(slide: FamilySlide) -> tuple[SetText, int]:
    """The body in the narrowest column that keeps it large, or in the widest one."""
    height = floor_of(slide) - _FIELD - 100
    for width in _BODY_WIDTHS:
        laid = fit(slide.body, bold(60), Room(width, height))
        if laid.fits and laid.size >= _LARGE:
            return laid, width
    return laid, width


def _numbered_field(slide: FamilySlide) -> tuple[str, float, bool]:
    """The red field: a photo tilted into its corner, and the body beside it.

    Also says where the body starts, which is as far as the photo may be written on, and
    whether it fits.
    """
    end = floor_of(slide)
    if slide.picture is None:
        laid = fit(slide.body, bold(76), Room(_WIDTH, end - _FIELD - 130))
        top = max(_FIELD + 56, (_FIELD + end - laid.height) / 2 + 8)
        text = words(slide.body, laid, Place(MARGIN, top, _WIDTH))
        return text, SLIDE_WIDTH, laid.fits
    if not slide.body:
        photo = Place(-60, _FIELD + 52, SLIDE_WIDTH + 120, 640, -2)
        return picture_block(slide.picture, photo), SLIDE_WIDTH, True
    laid, width = _beside(slide)
    left = SLIDE_WIDTH - MARGIN + 14 - width
    photo = Place(-90, _FIELD + 52, left + 48, 620, -3)
    text = words(slide.body, laid, Place(left, _FIELD + 66, width))
    return picture_block(slide.picture, photo) + text, left, laid.fits


def _numbered(slide: FamilySlide) -> DrawnSlide:
    """A giant number with the title beside it, over a red field."""
    left = MARGIN + _NUMERAL_WIDTH
    width = SLIDE_WIDTH - left - 40
    laid = fit(slide.heading, brush(172), Room(width, _FIELD - 190))
    top = max(150.0, (_FIELD - laid.height) / 2 + 20)
    field, free, fits = _numbered_field(slide)
    markup = (
        drawing(torn(0, "red", 2) + torn_until(_FIELD, "yellow") + _giant(_sign(slide)))
        + field
        + title(slide.heading, laid, Place(left, top, width))
        + label_slot(MARGIN, _FIELD - TAG_RISE)
        + imprint(slide)
    )
    credit = credit_place(0, low_credit(slide), min(620, free - 10))
    return DrawnSlide(markup, "numero", credit, fits and laid.fits)


def _banner(slide: FamilySlide) -> DrawnSlide:
    """Everything said at the top, on red, over a photo from side to side."""
    laid = fit(slide.heading, brush(196), Room(_WIDTH, 400))
    top = 44 + head_room(laid.size, _WIDTH)
    under, end = top + laid.height + 34, floor_of(slide)
    rooms = [Room(_WIDTH, height) for height in (270, end - under - 62 - _LEAST_PHOTO)]
    text = fit_in_one_of(slide.body, bold(58), rooms)
    edge = under + text.height + 62
    seal = Burst(SLIDE_WIDTH - 170, end - 170, 150, 150)
    shapes = torn_until(edge, "red") + burst(seal, "yellow")
    photo = Place(0, edge - 30, SLIDE_WIDTH, end - edge + 30)
    markup = (
        picture_block(slide.picture, photo)
        + drawing(shapes + numeral(_sign(slide), seal, "red"))
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + words(slide.body, text, Place(MARGIN, under, _WIDTH))
    )
    markup += label_slot(MARGIN, edge - TAG_RISE) + imprint(slide)
    credit = credit_place(0, low_credit(slide), 620)
    return DrawnSlide(markup, "faixa", credit, laid.fits and text.fits)


def _plain_banner(slide: FamilySlide) -> DrawnSlide:
    """The same without a photo: larger, over a yellow sheet at the foot."""
    foot = floor_of(slide) - _SHEET
    laid = fit(slide.heading, brush(196), Room(_WIDTH, 560))
    head = head_room(laid.size, _WIDTH)
    most = foot - 100 - head - laid.height
    rooms = [Room(_WIDTH, height) for height in (330, most)]
    text = fit_in_one_of(slide.body, bold(88), rooms)
    free = foot - 84 - head - laid.height - text.height
    top = 44 + head + max(0, free / 2)
    seal = Burst(SLIDE_WIDTH - 170, foot + 70, 138, 138)
    shapes = torn(foot, "yellow") + burst(seal, "green")
    markup = (
        drawing(shapes + numeral(_sign(slide), seal, "yellow"))
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + words(slide.body, text, Place(MARGIN, top + laid.height + 34, _WIDTH))
    )
    markup += label_slot(MARGIN, foot - TAG_RISE) + imprint(slide)
    return DrawnSlide(markup, "faixa", NO_CREDIT, laid.fits and text.fits)


@dataclass(frozen=True)
class _Board:
    """The board with its title and the text under it, before it is hung."""

    title: SetText
    text: SetText

    @property
    def tall(self) -> float:
        """The board itself."""
        return self.title.height + head_room(self.title.size, 900) + 70

    def top(self, end: float, *, has_photo: bool) -> float:
        """At the foot under a photo, in the middle of a slide without one."""
        taken = self.tall + self.text.height
        if has_photo:
            foot = 76 if self.text.lines else 0
            return end - foot - taken - 40
        return max(170.0, (end - taken - 60) / 2 + 40)

    def shape(self, top: float) -> str:
        """The board, nailed a little crooked."""
        return (
            f'<path class="yellow" d="M-20 {top + 34:.0f} L1100 {top - 24:.0f} '
            f'L1100 {top + self.tall - 46:.0f} L-20 {top + self.tall:.0f}Z"/>'
        )


def _sign_board(slide: FamilySlide) -> DrawnSlide:
    """A yellow board nailed across the slide, between the photo and the body."""
    has_photo = slide.picture is not None
    board = _Board(
        fit(slide.heading, brush(168), Room(900, 330 if has_photo else 450)),
        fit(
            slide.body,
            bold(60 if has_photo else 88),
            Room(_WIDTH, 300 if has_photo else 420),
        ),
    )
    top = board.top(floor_of(slide), has_photo=has_photo)
    seal = Burst(SLIDE_WIDTH - 158, top - 66, 138, 138)
    shapes = board.shape(top) + burst(seal, "red")
    hung = Place(MARGIN, top + head_room(board.title.size, 900) + 22, 900)
    under = Place(MARGIN, top + board.tall + 26, _WIDTH)
    markup = (
        picture_block(slide.picture, Place(-20, -30, SLIDE_WIDTH + 40, top + 70))
        + drawing(shapes + numeral(_sign(slide), seal, "yellow"))
        + title(slide.heading, board.title, hung)
        + words(slide.body, board.text, under)
        + label_slot(MARGIN, HIGH_TAG)
        + imprint(slide)
    )
    fits = board.title.fits and board.text.fits
    return DrawnSlide(markup, "placa", fits=fits)


_TURNS = (_numbered, _banner, _sign_board)
_WITHOUT_PHOTO = (_numbered, _plain_banner, _sign_board)


def draw_text(slide: FamilySlide) -> DrawnSlide:
    """A slide with a title and a text."""
    turns = _TURNS if slide.picture else _WITHOUT_PHOTO
    others = (_banner, _plain_banner) if slide.picture else (_plain_banner,)
    return first_that_fits(slide, (turns[slide.turn % len(turns)], *others))


__all__ = ["draw_text"]
