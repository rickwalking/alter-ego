"""The slides with a list: a price table, or steps with brushed numbers."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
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
from .points import Scale, lay_points, list_markup
from .shapes import torn, torn_until

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_TABLE = Scale((96, 44), (58, 30), _WIDTH, (16, 74))
_BARE_TABLE = Scale((118, 44), (62, 30), _WIDTH, (16, 130))
_STEP_COLUMN = 150
_STEPS = Scale((92, 42), (54, 30), _WIDTH - _STEP_COLUMN, (16, 54))
_LEAST_PHOTO, _FOOT, _HEAD_GAP = 240, 130, 50
_SIDE_PHOTO = 440
_STEPS_FOOT = 62


def _heading(text: str, most: int) -> tuple[SetText, float]:
    """The title of a list and where its box starts."""
    laid = fit(text, brush(most), Room(_WIDTH, 270))
    return laid, 40 + head_room(laid.size, _WIDTH)


def _foot_text(slide: FamilySlide) -> tuple[SetText, float]:
    """The text at the foot, beside a photo or alone."""
    beside = slide.picture is not None
    width = _WIDTH - _SIDE_PHOTO if beside else _WIDTH
    return fit(slide.body, bold(56, 32), Room(width, 330 if beside else 230)), width


def _foot(slide: FamilySlide, edge: float) -> str:
    """What lies on the sheet at the foot: a photo, a text or both."""
    laid, width = _foot_text(slide)
    top = (edge + SLIDE_HEIGHT - laid.height) / 2 + 8
    text = words(slide.body, laid, Place(MARGIN, top, width))
    if not slide.body:
        return picture_block(
            slide.picture, Place(0, edge - 30, SLIDE_WIDTH, SLIDE_HEIGHT - edge + 30)
        )
    left = SLIDE_WIDTH - _SIDE_PHOTO + 24
    photo = Place(left, edge + 44, _SIDE_PHOTO + 60, SLIDE_HEIGHT - edge + 40, -3)
    return text + picture_block(slide.picture, photo)


def _foot_height(slide: FamilySlide) -> float:
    text = _foot_text(slide)[0].height
    if text:
        least = _LEAST_PHOTO if slide.picture else 0
        return max(least, text + 104)
    return _LEAST_PHOTO if slide.picture else _FOOT


def _table(slide: FamilySlide) -> DrawnSlide:
    """Names and prices on yellow, joined by a dotted line where they are short."""
    laid, top = _heading(slide.heading, 158)
    start = top + laid.height + _HEAD_GAP
    room = SLIDE_HEIGHT - start - _foot_height(slide) - 36
    points = lay_points(slide.points, _TABLE if slide.picture else _BARE_TABLE, room)
    edge = start + points.height + 58
    if slide.picture is None:
        edge = max(edge, SLIDE_HEIGHT - max(_foot_height(slide), 260))
    sheet = torn_until(edge, "yellow")
    markup = (
        ("" if slide.body else _foot(slide, edge))
        + drawing(sheet)
        + (_foot(slide, edge) if slide.body else "")
        + title(slide.heading, laid, Place(MARGIN, top, _WIDTH))
        + list_markup(points, Place(MARGIN, start, _WIDTH).css())
        + label_slot(MARGIN, edge - TAG_RISE)
    )
    left = SLIDE_WIDTH - _SIDE_PHOTO + 40 if slide.body else 0
    width = _SIDE_PHOTO - 40 if slide.body else 620
    return DrawnSlide(markup, "tabela", credit_place(left, LOW_CREDIT, width))


def _step(at: int, size: int) -> str:
    """The brushed number of a step, a good deal larger than its title."""
    return f'<b class="brush step" style="font-size:{size * 1.7:.0f}px">{at + 1}</b>'


def _steps_head(slide: FamilySlide, start: float) -> tuple[str, float]:
    """The title and the text over steps that begin at ``start``, and where they do.

    Without a photo they get all of the room above, in the middle of a red sheet.
    """
    text = fit(slide.body, bold(46, 32), Room(_WIDTH, 180))
    below = text.height + 30 if text.lines else 0
    room = 260 if slide.picture else start - below - 210
    laid = fit(slide.heading, brush(150 if slide.picture else 230), Room(_WIDTH, room))
    top = start - _HEAD_GAP - below - laid.height
    head = head_room(laid.size, _WIDTH)
    if slide.picture is None:
        top = max(head + 84, (top + head) / 2)
    markup = title(slide.heading, laid, Place(MARGIN, top, _WIDTH)) + words(
        slide.body, text, Place(MARGIN, top + laid.height + 30, _WIDTH)
    )
    return markup, top - head


def _steps_room(slide: FamilySlide) -> float:
    """What the steps may take: all that a small title, a text and a photo leave."""
    laid = fit(slide.heading, brush(96), Room(_WIDTH, 260))
    text = fit(slide.body, bold(46, 32), Room(_WIDTH, 180))
    said = laid.height + head_room(laid.size, _WIDTH) + text.height + _HEAD_GAP + 30
    least = _LEAST_PHOTO if slide.picture else 110
    return SLIDE_HEIGHT - said - least - _STEPS_FOOT


def _steps(slide: FamilySlide) -> DrawnSlide:
    """Numbered steps on green, under a photo from side to side."""
    points = lay_points(slide.points, _STEPS, _steps_room(slide))
    start = SLIDE_HEIGHT - _STEPS_FOOT - points.height
    said, edge = _steps_head(slide, start)
    if slide.picture:
        sheet = torn(edge - 10, "green")
    else:
        sheet = torn_until(start - _HEAD_GAP, "red")
    place = Place(MARGIN + _STEP_COLUMN, start, _WIDTH - _STEP_COLUMN).css()
    markup = (
        picture_block(slide.picture, Place(0, 0, SLIDE_WIDTH, edge + 40))
        + drawing(sheet)
        + said
        + list_markup(points, place, _step)
        + label_slot(MARGIN, HIGH_TAG if slide.picture else 14)
    )
    return DrawnSlide(markup, "passos")


_TURNS = (_table, _steps)


def draw_points(slide: FamilySlide) -> DrawnSlide:
    """A slide with a list of three or four items."""
    return _TURNS[slide.turn % len(_TURNS)](slide)


__all__ = ["draw_points"]
