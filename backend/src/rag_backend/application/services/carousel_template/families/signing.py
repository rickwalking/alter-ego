"""What signs the last slide of a family: lines of the identity and its portrait."""

from __future__ import annotations

import html
from collections.abc import Sequence

from rag_backend.application.services.carousel_template.families.blocks import (
    Look,
    Place,
)
from rag_backend.application.services.carousel_template.families.type_fit import (
    Room,
    Type,
    fit,
)
from rag_backend.application.services.carousel_template.identity import SlideIdentity

_LOGO_EDGE = 36
"""What stays free around a logo on a ground of its own."""

NOBODY = SlideIdentity("", "", None, None)
"""Who signs a carousel of which nothing is known."""

_TWO_LINES = 1.6
"""How tall, in type sizes, a place is that holds more than one line."""


def signed_line(text: str, look: Look, place: Place) -> str:
    """One text of the signature; a long name takes the lines its place has."""
    own = Place(place.left, place.top, place.width).css()
    if (place.height or 0) > _TWO_LINES * look.size:
        own += ";white-space:normal;text-wrap:balance"
    return (
        f'<div class="{look.name}" data-block data-room="{place.height:.0f}" '
        f'style="{own};font-size:{look.size}px">{html.escape(text)}</div>'
    )


def signed_up(
    lines: Sequence[tuple[str, str, Type]], under: Place, gap: int
) -> tuple[str, float]:
    """The lines of (class, text, type) from the top of ``under`` up, ``gap`` apart.

    Gives where they start too. The first one is the lowest; a missing one takes no room.
    """
    markup, foot = "", under.top
    for name, text, style in lines:
        if not text:
            continue
        laid = fit(text, style, Room(under.width, style.largest * 1.3))
        foot -= laid.height
        place = Place(under.left, foot, under.width, laid.height)
        markup = signed_line(text, Look("div", name, laid.size), place) + markup
        foot -= gap
    return markup, foot


def portrait(identity: SlideIdentity, place: Place, cut: str = "") -> str:
    """The photo of who signs, ``cut`` to a shape; nothing for who has none."""
    if not identity.avatar_src:
        return ""
    source = html.escape(identity.avatar_src, quote=True)
    return (
        f'<div class="closing-avatar" style="{place.css()}{cut}">'
        f'<img src="{source}" alt="" /></div>'
    )


def logo(identity: SlideIdentity, place: Place, ground: str = "") -> str:
    """The mark of a company, whole, on ``ground`` if it needs one of its own."""
    if not identity.avatar_src:
        return ""
    source = html.escape(identity.avatar_src, quote=True)
    under = f";background:{ground};padding:{_LOGO_EDGE}px" if ground else ""
    return (
        f'<div class="closing-avatar logo" style="{place.css()}{under}">'
        f'<img src="{source}" alt="" style="object-fit:contain" /></div>'
    )


__all__ = ["NOBODY", "logo", "portrait", "signed_line", "signed_up"]
