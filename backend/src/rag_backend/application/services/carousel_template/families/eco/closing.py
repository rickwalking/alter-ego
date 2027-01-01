"""The last slide: the answer comes back large, and who signs it lies in the valley."""

from __future__ import annotations

import math

from rag_backend.application.services.carousel_template.families.kit import (
    NOBODY,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Look,
    Place,
    Room,
    credit_place,
    drawing,
    fit,
    logo,
    portrait,
    signed_line,
)
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    handle_with_at,
)

from .lettering import (
    MARGIN,
    TALL,
    TOP,
    WIDTH,
    fat,
    lead_of,
    notice,
    plain,
    tag,
    tall_for,
    title,
)
from .marks import Marks, marks_of
from .ridge import Node, Ridge, crossing
from .scene import foot_of, hill, rising

_MIDDLE = SLIDE_WIDTH / 2
_FACE, _RISES, _RIM = 290, 1.25, 12
_CLEAR = 44


def _signature(identity: SlideIdentity, foot: float) -> tuple[str, float]:
    """The lines that sign the slide, from its foot up, and where they start."""
    lines = (
        ("plain site", identity.website or "", plain(44, 24)),
        ("plain handle", handle_with_at(identity.handle), plain(52, 24)),
        ("tall name", identity.name, tall_for(identity.name, 330, 104)),
    )
    markup, top = "", foot
    for name, text, style in lines:
        if not text:
            continue
        laid = fit(text, style, Room(WIDTH, max(style.largest * 1.2, 0)))
        marks = marks_of(text) if style.face == TALL else Marks(0, 0)
        top -= laid.height + marks.below(style.leading) * laid.size
        place = Place(MARGIN, top, WIDTH, laid.height)
        markup = signed_line(text, Look("div", name, laid.size), place) + markup
        top -= 8 + marks.above(style.leading) * laid.size
    return markup, top


def _disc(identity: SlideIdentity, face: Place) -> str:
    """The mark of a company, whole, on a dark disc."""
    inner = face.width / math.sqrt(2) - _RIM
    edge = (face.width - inner) / 2
    mark = logo(identity, Place(face.left + edge, face.top + edge, inner, inner))
    half = face.width / 2
    disc = (
        f'<circle class="night" cx="{face.left + half:.0f}" '
        f'cy="{face.top + half:.0f}" r="{half:.0f}"/>'
    )
    return mark and drawing(disc) + mark


def draw_closing(slide: FamilySlide) -> DrawnSlide:
    """The question of the last slide and its author, with whatever is known."""
    identity = slide.identity or NOBODY
    signed, top = _signature(identity, foot_of(slide))
    low = top - _CLEAR
    ridge = Ridge((
        crossing(slide.number - 1, at_end=False),
        Node(_MIDDLE, low, _RISES, -_RISES),
        Node(SLIDE_WIDTH, 520, -0.3),
    ))
    has_face = bool(identity.avatar_src)
    face = Place(_MIDDLE - _FACE / 2, low - _FACE - 70, _FACE, _FACE)
    end = face.top - 30 if has_face else ridge.highest(MARGIN, SLIDE_WIDTH - MARGIN)
    laid = fit(slide.heading, fat(150), Room(WIDTH, end - TOP))
    sign = _disc(identity, face) if slide.is_logo else portrait(identity, face)
    markup = (
        hill(ridge)
        + ("" if has_face else rising(ridge, TOP + laid.height))
        + sign
        + title(slide.heading, laid, Place(MARGIN, TOP, WIDTH))
        + signed
        + tag()
        + notice(slide)
    )
    variables = credit_place(0, low - 70, 440) | lead_of(identity.name)
    return DrawnSlide(markup, "volta", variables, laid.fits)


__all__ = ["draw_closing"]
