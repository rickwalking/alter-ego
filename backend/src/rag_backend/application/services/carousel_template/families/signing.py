"""What signs the last slide of a family: lines of the identity and its portrait."""

from __future__ import annotations

import html

from rag_backend.application.services.carousel_template.families.blocks import (
    Look,
    Place,
)
from rag_backend.application.services.carousel_template.identity import SlideIdentity

NOBODY = SlideIdentity("", "", None, None)
"""Who signs a carousel of which nothing is known."""


def signed_line(text: str, look: Look, place: Place) -> str:
    """One line of the signature, in a place as tall as its letters need."""
    own = Place(place.left, place.top, place.width).css()
    return (
        f'<div class="{look.name}" data-block data-room="{place.height:.0f}" '
        f'style="{own};font-size:{look.size}px">{html.escape(text)}</div>'
    )


def portrait(identity: SlideIdentity, place: Place, cut: str = "") -> str:
    """The photo of who signs, ``cut`` to a shape; nothing for who has none."""
    if not identity.avatar_src:
        return ""
    source = html.escape(identity.avatar_src, quote=True)
    return (
        f'<div class="closing-avatar" style="{place.css()}{cut}">'
        f'<img src="{source}" alt="" /></div>'
    )


__all__ = ["NOBODY", "portrait", "signed_line"]
