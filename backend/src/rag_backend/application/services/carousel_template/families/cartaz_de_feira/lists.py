"""The slides with a list: a price table, or steps with brushed numbers."""

from __future__ import annotations

from dataclasses import dataclass, replace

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
    HIGH_TAG,
    MARGIN,
    SMALLEST_BOLD,
    SMALLEST_BRUSH,
    TAG_RISE,
    bold,
    brush,
    head_room,
    imprint,
    title,
    words,
)
from .points import LaidPoints, Scale, lay_points, least_height, list_markup
from .shapes import torn, torn_until

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_TABLE = Scale((96, 44), (58, SMALLEST_BOLD), _WIDTH, (16, 74))
_BARE_TABLE = Scale((118, 44), (62, SMALLEST_BOLD), _WIDTH, (16, 130))
_STEP_COLUMN = 150
_STEPS = Scale((92, 42), (54, SMALLEST_BOLD), _WIDTH - _STEP_COLUMN, (16, 54))
_LEAST_PHOTO, _FOOT, _HEAD_GAP = 240, 130, 50
_SIDE_PHOTO = 440
_STEPS_FOOT = 62
_FOOT_PAD, _LEAST_STRIP, _SHEET_END = 116, 190, 58
_TITLE_ROOMS = (270, 200, 150)
"""A long text under the table makes its title smaller."""

_HIGH_TITLE = 84


@dataclass(frozen=True)
class _Foot:
    """What lies under the table: a text, a photo, or a text with a photo by it."""

    text: SetText
    width: float
    strip: float = 0
    beside: bool = False

    @property
    def height(self) -> float:
        """What it takes, down to the end of the poster."""
        said = self.text.height + _FOOT_PAD if self.text.lines else 0
        if self.beside:
            return max(_LEAST_PHOTO, said)
        return max(said + self.strip, _FOOT)

    def drawn(self, slide: FamilySlide, edge: float) -> str:
        """The foot under a sheet that ends at ``edge``."""
        end = floor_of(slide)
        top = max(edge + 48, (edge + end - self.strip - self.text.height) / 2 + 8)
        said = words(slide.body, self.text, Place(MARGIN, top, self.width))
        if self.beside:
            left = SLIDE_WIDTH - _SIDE_PHOTO + 24
            photo = Place(left, edge + 44, _SIDE_PHOTO + 60, end - edge + 40, -3)
        elif self.strip:
            start = end - self.strip
            photo = Place(-60, start + 20, SLIDE_WIDTH + 120, self.strip + 60, -2)
        else:
            return said
        return said + picture_block(slide.picture, photo)

    def credit(self, slide: FamilySlide) -> dict[str, str]:
        """Where the author of the photo is named."""
        if not self.beside and not self.strip:
            return NO_CREDIT
        left = SLIDE_WIDTH - _SIDE_PHOTO + 40 if self.beside else 0
        width = _SIDE_PHOTO - 40 if self.beside else 620
        return credit_place(left, low_credit(slide), width)


def _feet(slide: FamilySlide, most: float) -> list[_Foot]:
    """The ways to lay the foot, from the one with the largest photo to none at all.

    ``most`` is what a list at its smallest leaves for it.
    """
    sizes = bold(56)
    beside = fit(slide.body, sizes, Room(_WIDTH - _SIDE_PHOTO, 330))
    ways = [_Foot(beside, _WIDTH - _SIDE_PHOTO, beside=True)] if slide.picture else []
    strips = (_LEAST_STRIP, 0) if slide.picture else (0,)
    for strip in strips:
        rooms = [Room(_WIDTH, height) for height in (230, most - strip - _FOOT_PAD)]
        ways.append(_Foot(fit_in_one_of(slide.body, sizes, rooms), _WIDTH, strip))
    small = bold(SMALLEST_BOLD)
    ways.append(_Foot(fit(slide.body, small, Room(_WIDTH, most)), _WIDTH))
    return ways


def _table_with(slide: FamilySlide, laid: SetText, foot: _Foot) -> DrawnSlide:
    top = 40 + head_room(laid.size, _WIDTH)
    start = top + laid.height + _HEAD_GAP
    room = floor_of(slide) - start - foot.height - _SHEET_END
    points = lay_points(slide.points, _TABLE if slide.picture else _BARE_TABLE, room)
    edge = start + points.height + _SHEET_END
    if slide.picture is None:
        edge = max(edge, floor_of(slide) - max(foot.height, 260))
    markup = (
        drawing(torn_until(edge, "yellow"))
        + foot.drawn(slide, edge)
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + list_markup(points, Place(MARGIN, start, _WIDTH).css())
        + label_slot(MARGIN, edge - TAG_RISE)
        + imprint(slide)
    )
    fits = laid.fits and points.fits and foot.text.fits
    return DrawnSlide(markup, "tabela", foot.credit(slide), fits)


def _said_table(slide: FamilySlide) -> DrawnSlide:
    """The table over a text: the title and the photo give way to a long one."""
    for height in _TITLE_ROOMS:
        laid = fit(slide.heading, brush(158), Room(_WIDTH, height))
        above = 40 + head_room(laid.size, _WIDTH) + laid.height + _HEAD_GAP
        least = least_height(slide.points, _TABLE) + _SHEET_END
        for foot in _feet(slide, floor_of(slide) - above - least):
            drawn = _table_with(slide, laid, foot)
            if drawn.fits:
                return drawn
    return drawn


def _table(slide: FamilySlide) -> DrawnSlide:
    """Names and prices on yellow, joined by a dotted line where they are short."""
    if slide.body:
        return _said_table(slide)
    laid = fit(slide.heading, brush(158), Room(_WIDTH, _TITLE_ROOMS[0]))
    top = 40 + head_room(laid.size, _WIDTH)
    start = top + laid.height + _HEAD_GAP
    end = floor_of(slide)
    foot = _LEAST_PHOTO if slide.picture else _FOOT
    scale = _TABLE if slide.picture else _BARE_TABLE
    points = lay_points(slide.points, scale, end - start - foot - 36)
    edge = start + points.height + _SHEET_END
    if slide.picture is None:
        edge = max(edge, end - 260)
    photo = Place(0, edge - 30, SLIDE_WIDTH, end - edge + 30)
    markup = (
        picture_block(slide.picture, photo)
        + drawing(torn_until(edge, "yellow"))
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + list_markup(points, Place(MARGIN, start, _WIDTH).css())
        + label_slot(MARGIN, edge - TAG_RISE)
        + imprint(slide)
    )
    credit = credit_place(0, low_credit(slide), 620)
    return DrawnSlide(markup, "tabela", credit, laid.fits and points.fits)


def _step(at: int, size: int) -> str:
    """The brushed number of a step, a good deal larger than its title."""
    return f'<b class="brush step" style="font-size:{size * 1.7:.0f}px">{at + 1}</b>'


@dataclass(frozen=True)
class _Steps:
    """The steps with the text over them, both at their sizes.

    ``title`` is what a small title takes.
    """

    text: SetText
    points: LaidPoints
    start: float
    title: float

    @property
    def below_title(self) -> float:
        """What the text takes under the title."""
        return self.text.height + 30 if self.text.lines else 0


def _laid_steps(slide: FamilySlide) -> _Steps:
    """The text at a good size where the steps leave it, and the steps under it."""
    title_type = brush(96 if slide.picture else SMALLEST_BRUSH)
    laid = fit(slide.heading, title_type, Room(_WIDTH, 260))
    least = _LEAST_PHOTO if slide.picture else 110
    said = laid.height + head_room(laid.size, _WIDTH) + _HEAD_GAP + 30
    room = floor_of(slide) - said - least - _STEPS_FOOT
    most = room - least_height(slide.points, _STEPS)
    rooms = [Room(_WIDTH, height) for height in (180, most)]
    text = fit_in_one_of(slide.body, bold(46), rooms)
    points = lay_points(slide.points, _STEPS, room - text.height)
    return _Steps(
        text, points, floor_of(slide) - _STEPS_FOOT - points.height, laid.height
    )


def _steps_title(slide: FamilySlide, steps: _Steps) -> tuple[SetText, float]:
    """The title and where its box starts.

    Without a photo it gets all of the room above, in the middle of a red sheet.
    """
    above = max(steps.title, steps.start - steps.below_title - 210)
    room = 260 if slide.picture else above
    laid = fit(slide.heading, brush(150 if slide.picture else 230), Room(_WIDTH, room))
    top = steps.start - _HEAD_GAP - steps.below_title - laid.height
    if slide.picture is None:
        head = head_room(laid.size, _WIDTH)
        top = max(head + _HIGH_TITLE, (top + head) / 2)
    return laid, top


def _steps(slide: FamilySlide) -> DrawnSlide:
    """Numbered steps on green, under a photo from side to side."""
    steps = _laid_steps(slide)
    laid, top = _steps_title(slide, steps)
    edge = top - head_room(laid.size, _WIDTH)
    if slide.picture:
        sheet = torn(edge - 10, "green")
    else:
        sheet = torn_until(steps.start - _HEAD_GAP, "red")
    place = Place(MARGIN + _STEP_COLUMN, steps.start, _WIDTH - _STEP_COLUMN).css()
    markup = (
        picture_block(slide.picture, Place(0, 0, SLIDE_WIDTH, edge + 40))
        + drawing(sheet)
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + words(slide.body, steps.text, Place(MARGIN, top + laid.height + 30, _WIDTH))
        + list_markup(steps.points, place, _step)
        + label_slot(MARGIN, HIGH_TAG if slide.picture else 14)
        + imprint(slide)
    )
    credit = {} if slide.picture else NO_CREDIT
    fits = laid.fits and steps.text.fits and steps.points.fits
    return DrawnSlide(markup, "passos", credit, fits)


def _bare_steps(slide: FamilySlide) -> DrawnSlide:
    """The steps without their photo, where the texts need its place."""
    return _steps(replace(slide, picture=None))


_TURNS = ((_table,), (_steps, _bare_steps))


def draw_points(slide: FamilySlide) -> DrawnSlide:
    """A slide with a list of three or four items."""
    return first_that_fits(slide, _TURNS[slide.turn % len(_TURNS)])


__all__ = ["draw_points"]
