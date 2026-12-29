"""The last slide: the question, who asks it, and the end of the chart."""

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

from .chart import Chart, columns
from .lettering import MARGIN, TOP, display, plain, title

_WIDTH = SLIDE_WIDTH - 2 * MARGIN
_CHART = 330
_FACE = Place(SLIDE_WIDTH - 330, SLIDE_HEIGHT - 500, 330, 500)
"""The portrait stands as the last and tallest column."""

_NOBODY = SlideIdentity("", "", None, None)


def _signature(identity: SlideIdentity) -> str:
    """The lines that sign the slide, from the chart up; a missing one takes no room."""
    width = _WIDTH - (_FACE.width if identity.avatar_src else 0)
    lines = (
        ("plain site", identity.website or "", plain(42, 24)),
        ("plain handle", handle_with_at(identity.handle), plain(48, 24)),
        ("figure name", identity.name, display(130, 48)),
    )
    markup, foot = "", float(SLIDE_HEIGHT - _CHART - 24)
    for name, text, style in lines:
        if not text:
            continue
        laid = fit(text, style, Room(width, style.largest * 1.3))
        foot -= laid.height
        place = Place(MARGIN, foot, width).css()
        markup = (
            f'<div class="{name}" data-block data-room="{laid.height:.0f}" '
            f'style="{place};font-size:{laid.size}px">{html.escape(text)}</div>{markup}'
        )
        foot -= 6
    return markup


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
    laid = fit(slide.heading, display(250), Room(_WIDTH, 640))
    chart, _ = columns(Chart(SLIDE_HEIGHT, _CHART), None, ("ink", "ink"))
    markup = (
        chart
        + title(slide.heading, laid, Place(MARGIN, TOP, _WIDTH))
        + _face(identity)
        + _signature(identity)
        + label_slot(MARGIN, SLIDE_HEIGHT - 64)
    )
    credit = credit_place(0, SLIDE_HEIGHT - 136, 620)
    return DrawnSlide(markup, "fim", credit, fits=laid.fits)


__all__ = ["draw_closing"]
