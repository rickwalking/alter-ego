"""The frames of the film: a photo or a piece of it, and the strip it is on."""

from __future__ import annotations

from dataclasses import replace

from rag_backend.application.services.carousel_template.families.blocks import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    Place,
    drawing,
    picture_block,
)
from rag_backend.application.services.carousel_template.families.contract import (
    Picture,
)

_HOLE, _HOLE_HEIGHT, _HOLES = 44, 62, 11
_HOLE_SIDE = 26
REEL = 104
"""What the holes of the strip take at each side of a slide without a photo."""


def reel(end: float = SLIDE_HEIGHT) -> str:
    """The holes along both sides of the film, down to ``end``."""
    pitch = SLIDE_HEIGHT / _HOLES
    tops = [pitch * (at + 0.5) - _HOLE_HEIGHT / 2 for at in range(_HOLES)]
    return drawing(
        "".join(
            f'<rect class="hole" x="{left}" y="{top:.0f}" width="{_HOLE}" '
            f'height="{_HOLE_HEIGHT}" rx="12"/>'
            for top in tops
            if top + _HOLE_HEIGHT < end - 10
            for left in (_HOLE_SIDE, SLIDE_WIDTH - _HOLE_SIDE - _HOLE)
        )
    )


def frame(picture: Picture | None, place: Place, name: str = "") -> str:
    """One frame of the film; dark where there is no photo."""
    if picture is None:
        return drawing(
            f'<rect class="dark" x="{place.left:.0f}" y="{place.top:.0f}" '
            f'width="{place.width:.0f}" height="{place.height or 0:.0f}"/>'
        )
    return picture_block(picture, place, name)


def unsigned(picture: Picture | None) -> Picture | None:
    """The same photo in another frame, where its author is not named again."""
    return None if picture is None else replace(picture, credit="")


__all__ = ["REEL", "frame", "reel", "unsigned"]
