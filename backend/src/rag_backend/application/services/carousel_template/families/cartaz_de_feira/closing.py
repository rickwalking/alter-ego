"""The last slide: a question in a burst, signed by whoever signs the carousel."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.kit import (
    NOBODY,
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Room,
    drawing,
    fit,
    label_slot,
    portrait,
    signed_line,
)
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    handle_with_at,
)

from .lettering import HIGH_TAG, MARGIN, bold, brush, title
from .shapes import Burst, burst

_STAR = Burst(SLIDE_WIDTH / 2, 500, 575, 500, 22)
_LINE = Room(790, 600)
_FACE = Burst(SLIDE_WIDTH - 200, SLIDE_HEIGHT - 185, 175, 175, 18)
_FOOT = 58


def _signature(identity: SlideIdentity) -> str:
    """The lines that sign the slide, from the foot up; a missing one takes no room."""
    beside = 2 * _FACE.across + 40 if identity.avatar_src else 0
    width = SLIDE_WIDTH - 2 * MARGIN - beside
    lines = (
        ("bold site", identity.website or "", bold(40, 24)),
        ("bold handle", handle_with_at(identity.handle), bold(46, 24)),
        ("brush name", identity.name, brush(120, 40)),
    )
    markup, foot = "", SLIDE_HEIGHT - _FOOT
    for name, text, style in lines:
        if not text:
            continue
        laid = fit(text, style, Room(width, style.largest * 1.3))
        foot -= laid.height
        place = Place(MARGIN, foot, width, laid.height)
        markup = signed_line(text, Look("div", name, laid.size), place) + markup
        foot -= 12
    return markup


def _face(identity: SlideIdentity) -> str:
    """The portrait, cut out as a burst; nothing for who has none."""
    if not identity.avatar_src:
        return ""
    size = _FACE.across * 2
    cut = Burst(size / 2, size / 2, size / 2, size / 2, _FACE.spikes).points()
    shape = ", ".join(
        f"{left}px {top}px" for left, top in (each.split(",") for each in cut.split())
    )
    place = Place(_FACE.left - size / 2, _FACE.top - size / 2, size, size)
    return portrait(identity, place, f";clip-path:polygon({shape})")


def draw_closing(slide: FamilySlide) -> DrawnSlide:
    """The question of the last slide and its author, with whatever is known."""
    identity = slide.identity or NOBODY
    laid = fit(slide.heading, brush(196), _LINE)
    left = (SLIDE_WIDTH - _LINE.width) / 2 - 8
    top = _STAR.top - laid.height / 2 + 24
    behind = Burst(_FACE.left, _FACE.top, 200, 200, _FACE.spikes)
    shapes = burst(_STAR, "yellow")
    if identity.avatar_src:
        shapes += burst(behind, "red")
    markup = (
        drawing(shapes)
        + title(slide.heading, laid, Place(left, top, _LINE.width))
        + _face(identity)
        + _signature(identity)
        + label_slot(MARGIN, HIGH_TAG)
    )
    return DrawnSlide(markup, "fecho", fits=laid.fits)


__all__ = ["draw_closing"]
