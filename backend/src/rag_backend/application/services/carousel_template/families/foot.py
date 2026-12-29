"""The foot of a slide: the strip with its source or notice, and where its room ends."""

from __future__ import annotations

import html
import math
from dataclasses import replace

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    Look,
    Place,
    drawing,
    source_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    Type,
    fit,
)

_STRIP, _LARGEST, _SMALLEST = 54, 28, 24
_LEAD_ROOM = 112
"""What the word for "source" takes before the name."""

_NOTICE_LINE, _NOTICE_LETTERS = 36, 60
"""A line of a notice, and how many letters surely fit on it."""

_CREDIT_ROOM = 62
"""What the author of a photo takes at its foot."""


def floor_of(slide: FamilySlide) -> int:
    """Where the room of a slide ends: at its end, or at the strip along its foot."""
    if slide.notice:
        lines = math.ceil(len(slide.notice) / _NOTICE_LETTERS)
        return SLIDE_HEIGHT - _STRIP - _NOTICE_LINE * (lines - 1)
    return SLIDE_HEIGHT - (_STRIP if slide.source else 0)


def low_credit(slide: FamilySlide) -> int:
    """Where the author of a photo at the foot of a slide is named."""
    return floor_of(slide) - _CREDIT_ROOM


def _ground(top: float) -> str:
    return drawing(
        f'<path class="strip" d="M0 {top} H{SLIDE_WIDTH} V{SLIDE_HEIGHT} H0Z"/>'
    )


def source_strip(slide: FamilySlide, style: Type, margin: int) -> str:
    """The strip along the foot with the source of the slide; nothing without one.

    ``style`` is how the family sets a text, and ``margin`` what it leaves at a side.
    """
    if not slide.source:
        return ""
    top, width = floor_of(slide), SLIDE_WIDTH - 2 * margin
    small = replace(style, largest=_LARGEST, smallest=_SMALLEST)
    size = fit(slide.source, small, Room(width - _LEAD_ROOM, _STRIP)).size
    place = Place(margin, top + (_STRIP - size * style.leading) / 2 + 2, width)
    return _ground(top) + source_block(slide, Look("p", "source", size), place)


def notice_strip(slide: FamilySlide, style: Type, margin: int) -> str:
    """The strip with what a company has to say; nothing without a notice."""
    if not slide.notice:
        return ""
    top, width = floor_of(slide), SLIDE_WIDTH - 2 * margin
    tall = SLIDE_HEIGHT - top
    small = replace(style, largest=_LARGEST, smallest=_SMALLEST)
    laid = fit(slide.notice, small, Room(width, tall))
    place = Place(margin, top + (tall - laid.height) / 2 + 2, width)
    return (
        _ground(top)
        + f'<p class="source notice" data-block data-room="{laid.height:.0f}" '
        f'style="{place.css()};font-size:{laid.size}px;white-space:normal">'
        f"{html.escape(slide.notice)}</p>"
    )


__all__ = ["floor_of", "low_credit", "notice_strip", "source_strip"]
