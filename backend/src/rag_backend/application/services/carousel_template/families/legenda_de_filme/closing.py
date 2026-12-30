"""The last slide: the credits, signed by who tells the story, and the question."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.kit import (
    NOBODY,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Room,
    credit_place,
    fit,
    floor_of,
    label_slot,
    logo,
    portrait,
    signed_line,
)
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    handle_with_at,
)

from .lettering import MARGIN, fit_spoken, gothic, notice, spoken

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_FACE = Place(MARGIN, 96, 400, 500)
_LOGO = Place(MARGIN, 96, 400, 400)
_GUTTER, _FOOT = 48, 150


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
        place = Place(left, top, width, laid.height)
        markup += signed_line(text, Look("div", name, laid.size), place)
        top += laid.height + 26
    return markup, top


def draw_closing(slide: FamilySlide) -> DrawnSlide:
    """The question of the last slide and its author, with whatever is known."""
    identity = slide.identity or NOBODY
    signed, end = _signature(identity)
    face, drawn = (_LOGO, logo) if slide.is_logo else (_FACE, portrait)
    if identity.avatar_src:
        end = max(end, face.top + (face.height or 0))
    foot = floor_of(slide) - _FOOT
    room = Room(SLIDE_WIDTH - 60, foot - end - 60)
    laid = fit_spoken(slide.heading, 118, room)
    top = foot - laid.height
    markup = (
        drawn(identity, face)
        + signed
        + spoken(slide.heading, laid, Place(30, top, room.width))
        + label_slot(0, floor_of(slide) - 64)
        + notice(slide)
    )
    credit = credit_place(0, floor_of(slide) - 132, 620)
    return DrawnSlide(markup, "elenco", credit, laid.fits)


__all__ = ["draw_closing"]
