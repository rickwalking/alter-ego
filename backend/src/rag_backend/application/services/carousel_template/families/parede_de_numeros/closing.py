"""The last slide: the question, who asks it, and the end of the chart."""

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

from .chart import Chart, columns
from .lettering import MARGIN, TOP, display, notice, plain, title

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_CHART, _GAP = 330, 16
_FACE_WIDTH, _FACE_HEIGHT = 330, 500
"""The portrait stands as the last and tallest column."""

_LOGO_GROUND = "var(--ink)"


def _signature(identity: SlideIdentity, floor: int) -> tuple[str, float]:
    """The lines that sign the slide, from the chart up, and where they start.

    A missing one takes no room.
    """
    width = _WIDTH - (_FACE_WIDTH if identity.avatar_src else 0)
    lines = (
        ("plain site", identity.website or "", plain(42, 24)),
        ("plain handle", handle_with_at(identity.handle), plain(48, 24)),
        ("figure name", identity.name, display(130, 48)),
    )
    markup, foot = "", float(floor - _CHART - 24)
    for name, text, style in lines:
        if not text:
            continue
        laid = fit(text, style, Room(width, style.largest * 1.3))
        foot -= laid.height
        place = Place(MARGIN, foot, width, laid.height)
        markup = signed_line(text, Look("div", name, laid.size), place) + markup
        foot -= 6
    return markup, foot


def draw_closing(slide: FamilySlide) -> DrawnSlide:
    """The question of the last slide and its author, with whatever is known."""
    identity = slide.identity or NOBODY
    floor = floor_of(slide)
    signed, top = _signature(identity, floor)
    laid = fit(slide.heading, display(250), Room(_WIDTH, min(640, top - TOP - _GAP)))
    face = Place(
        SLIDE_WIDTH - _FACE_WIDTH, floor - _FACE_HEIGHT, _FACE_WIDTH, _FACE_HEIGHT
    )
    chart, _ = columns(Chart(floor, _CHART), None, ("ink", "ink"))
    markup = (
        chart
        + title(slide.heading, laid, Place(MARGIN, TOP, _WIDTH))
        + (
            logo(identity, face, _LOGO_GROUND)
            if slide.is_logo
            else portrait(identity, face)
        )
        + signed
        + label_slot(MARGIN, floor - 64)
        + notice(slide)
    )
    credit = credit_place(0, floor - 136, 620)
    return DrawnSlide(markup, "fim", credit, fits=laid.fits)


__all__ = ["draw_closing"]
