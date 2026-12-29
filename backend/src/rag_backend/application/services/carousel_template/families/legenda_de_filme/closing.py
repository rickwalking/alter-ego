"""The last slide: the credits, signed by who tells the story, and the question."""

from __future__ import annotations

import html

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    Place,
    credit_place,
    label_slot,
)
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    fit,
)
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    handle_with_at,
)

from .lettering import MARGIN, fit_spoken, gothic, spoken

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_FACE = Place(MARGIN, 96, 400, 500)
_GUTTER, _FOOT = 48, 150
_NOBODY = SlideIdentity("", "", None, None)


def _signature(identity: SlideIdentity) -> tuple[str, float]:
    """The names of the credits, and where they end; a missing one takes no room."""
    left = _FACE.width + _FACE.left + _GUTTER if identity.avatar_src else MARGIN
    width = SLIDE_WIDTH - MARGIN - left
    lines = (
        ("gothic name", identity.name, gothic(190, 60)),
        ("gothic handle", handle_with_at(identity.handle), gothic(96, 34)),
        ("gothic site", identity.website or "", gothic(96, 34)),
    )
    markup, top = "", _FACE.top
    for name, text, style in lines:
        if not text:
            continue
        laid = fit(text, style, Room(width, 260))
        place = Place(left, top, width).css()
        markup += (
            f'<div class="{name}" data-block data-room="{laid.height:.0f}" '
            f'style="{place};font-size:{laid.size}px">{html.escape(text)}</div>'
        )
        top += laid.height + 26
    return markup, top


def _face(identity: SlideIdentity) -> str:
    if not identity.avatar_src:
        return ""
    source = html.escape(identity.avatar_src, quote=True)
    return (
        f'<div class="closing-avatar" style="{_FACE.css()}">'
        f'<img src="{source}" alt="" /></div>'
    )


def draw_closing(slide: FamilySlide) -> DrawnSlide:
    """The question of the last slide and its author, with whatever is known."""
    identity = slide.identity or _NOBODY
    signed, end = _signature(identity)
    if identity.avatar_src:
        end = max(end, _FACE.top + (_FACE.height or 0))
    room = Room(SLIDE_WIDTH - 60, SLIDE_HEIGHT - _FOOT - end - 60)
    laid = fit_spoken(slide.heading, 118, room)
    top = SLIDE_HEIGHT - _FOOT - laid.height
    markup = (
        _face(identity)
        + signed
        + spoken(slide.heading, laid, Place(30, top, room.width))
        + label_slot(0, SLIDE_HEIGHT - 64)
    )
    credit = credit_place(0, SLIDE_HEIGHT - 132, 620)
    return DrawnSlide(markup, "elenco", credit, laid.fits)


__all__ = ["draw_closing"]
