"""A photo in the valley: on a board by the road, or seen through a window."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_HEIGHT,
    FamilySlide,
    Place,
    credit_place,
    drawing,
    picture_block,
)

from .valley import FOOT

_CREDIT = 70
_POST = 26


def _over(inner: str) -> str:
    """Shapes that lie on a photo and let a person reach it."""
    return f'<div class="over">{drawing(inner)}</div>'


@dataclass(frozen=True)
class Shown:
    """A photo in its frame: what is drawn behind, the photo and what is over it."""

    behind: str
    photo: str
    over: str
    credit: dict[str, str]


def board(slide: FamilySlide, place: Place) -> Shown:
    """The photo on a wooden board that stands on two posts, a little crooked."""
    left, top, wide = place.left, place.top, place.width
    tall = place.height or 0
    end = top + tall
    posts = "".join(
        f'<path class="post" stroke-width="{thick}" '
        f'd="M{left + wide * at:.0f} {end - 20:.0f}'
        f'L{left + wide * at - 6:.0f} {FOOT}"/>'
        for at in (0.16, 0.84)
        for thick in (_POST + 14, _POST - 8)
    ).replace(f'"{_POST - 8}"', f'"{_POST - 8}" data-inner')
    turned = f'transform="rotate({place.turn} {left:.0f} {top:.0f})"'
    box = f"M{left:.0f} {top:.0f}h{wide:.0f}v{tall:.0f}h-{wide:.0f}Z"
    lamps = "".join(
        f"M{left + wide * at:.0f} {top - 6:.0f}l-6 -34l34 -4" for at in (0.2, 0.5, 0.8)
    )
    rail = (
        f"M{left - 22:.0f} {end + 8:.0f}L{left + wide + 24:.0f} {end - 2:.0f}"
        f"l4 32L{left - 20:.0f} {end + 40:.0f}Z"
    )
    over = (
        f'<g {turned}><g class="sc">'
        f'<path class="ln" stroke-width="12" d="{lamps}"/></g>'
        f'<path class="edge wide" d="{box}"/><path class="edge" d="{box}"/>'
        f'<g class="sc"><path class="p o" d="{rail}"/></g></g>'
    )
    credit = credit_place(left + 24, end - _CREDIT - 14, wide - 48)
    return Shown(posts, picture_block(slide.picture, place), _over(over), credit)


def _hole(place: Place) -> str:
    tall = place.height or 0
    return (
        f"M{place.left:.0f} {place.top:.0f}v{tall:.0f}h{place.width:.0f}v-{tall:.0f}Z"
    )


def window(slide: FamilySlide, place: Place) -> Shown:
    """The photo behind the panes of one wide window with its shutters open."""
    left, top, wide = place.left, place.top, place.width
    tall = place.height or 0
    right, end, middle = left + wide, top + tall, left + wide / 2
    shutters = "".join(
        f"M{x:.0f} {top:.0f}l{by} 34V{end - 34:.0f}l{-by} 34Z"
        for x, by in ((left, -76), (right, 76))
    )
    slats = "".join(
        f"M{x:.0f} {top + 80 + step * 52:.0f}l44 {tilt}"
        for x, tilt in ((left - 60, -12), (right + 16, 12))
        for step in range(max(0, int((tall - 130) // 52)))
    )
    over = (
        f'<g class="sc"><path class="s o" d="{shutters}"/>'
        f'<path class="ld" stroke-width="8" d="{slats}"/></g>'
        f'<path class="edge wide" d="{_hole(place)}"/>'
        f'<path class="edge" d="{_hole(place)}"/>'
        f'<path class="edge pane" d="M{middle:.0f} {top:.0f}V{end:.0f}"/>'
        f'<g class="sc"><path class="d o" d="M{left - 30:.0f} {end:.0f}'
        f'L{right + 30:.0f} {end - 6:.0f}l8 40L{left - 38:.0f} {end + 42:.0f}Z"/></g>'
    )
    credit = credit_place(left + 24, end - _CREDIT - 14, wide / 2 - 48)
    return Shown("", picture_block(slide.picture, place), _over(over), credit)


def panes(slide: FamilySlide, holes: list[Place], color: str) -> Shown:
    """One tall photo behind a wall, seen through a window for each point."""
    first, last = holes[0], holes[-1]
    tall = last.top + (last.height or 0) - first.top
    whole = Place(first.left, first.top, first.width, tall)
    cut = "".join(map(_hole, holes))
    cover = (
        f"M{first.left - 20:.0f} {first.top - 20:.0f}h{first.width + 40:.0f}"
        f"v{tall + 40:.0f}h-{first.width + 40:.0f}Z{cut}"
    )
    over = (
        f'<path class="{color}" fill-rule="evenodd" d="{cover}"/>'
        f'<path class="edge small" d="{cut}"/><path class="edge pane" d="{cut}"/>'
    )
    credit = credit_place(first.left, SLIDE_HEIGHT - 126, 620)
    return Shown("", picture_block(slide.picture, whole), _over(over), credit)


__all__ = ["Shown", "board", "panes", "window"]
