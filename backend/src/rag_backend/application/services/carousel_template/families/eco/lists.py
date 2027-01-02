"""The slides with a list: steps with growing figures, or the layers of the hill."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    drawing,
    first_that_fits,
)

from .head import Share, lay_sky
from .items import Items, Shape, lay_items, least_items
from .lettering import MARGIN, TALL, WIDTH, note, tag
from .ridge import Gap, Node, Ridge, level_ridge
from .scene import arch, foot_of, seen_through

_FIGURES = 132
_STEPS = Shape(
    "steps", MARGIN + _FIGURES, WIDTH - _FIGURES, sizes=(100, 54), grows=True
)
_LAYERS = Shape("layers", MARGIN, WIDTH, sizes=(96, 54), pad=44, most=90)
_CLOSE = Shape("layers", MARGIN, WIDTH, sizes=(54, 44), pad=22, most=40)
"""For four long points: less is free in each of them."""

_CLEAR = 34
_CAPITAL = 0.844
_PHOTO = 210
_TINTS = ("ground", "night")
_NAMES = ("camadas", "degraus")

Way = Callable[[FamilySlide], DrawnSlide]


def _figures(items: Items, top: float) -> str:
    """The number of each step, as tall as the step."""
    drawn = ""
    for turn, start in enumerate(items.tops(top)):
        size = min((items.items[turn].height - 26) / _CAPITAL, 330)
        wide = min(1.6, (_FIGURES - 34) / (TALL.width(str(turn + 1)) * size))
        foot = start + size * _CAPITAL + 4
        drawn += (
            f'<text class="shout figure" style="font-size:{size:.0f}px" '
            f'transform="translate({MARGIN} {foot:.0f}) scale({wide:.2f} 1)">'
            f"{turn + 1}</text>"
        )
    return drawing(drawn)


def _layers(items: Items, top: float) -> str:
    """The ground of each item but the first, one in front of the other."""
    drawn = ""
    for turn, start in enumerate(items.tops(top)[1:], start=1):
        side = SLIDE_WIDTH * (0.34 if turn % 2 else 0.68)
        line = Ridge((
            Node(0, start + 6, 0),
            Node(side, start - 14, 0),
            Node(SLIDE_WIDTH, start + 6, 0),
        ))
        drawn += line.ground(_TINTS[turn % 2], SLIDE_HEIGHT)
    return drawing(drawn)


def _listed(shape: Shape, photo: int, slide: FamilySlide) -> DrawnSlide:
    """The list in the ground, as high as it needs, under what is said in the sky."""
    foot = foot_of(slide) + (shape.pad / 2 if shape is not _STEPS else 0)
    head, room = lay_sky(slide, Share(foot, least_items(slide.points, shape), photo))
    items = lay_items(slide.points, shape, room)
    top = foot - items.height
    high = head.end + _CLEAR / 2
    front = level_ridge(slide.number, Gap(high, top - _CLEAR / 2, items.right))
    shown, variables = seen_through(
        slide.picture if photo else None,
        arch(slide.number, max(high, top - photo)),
        front,
    )
    is_steps = shape is _STEPS
    shown += _figures(items, top) if is_steps else _layers(items, top)
    markup = shown + head.drawn(slide) + items.markup(top) + tag() + note(slide)
    fits = head.fits and items.fits
    return DrawnSlide(markup, _NAMES[is_steps], variables, fits)


def draw_points(slide: FamilySlide) -> DrawnSlide:
    """A slide with a list of three or four items."""
    shape = _STEPS if slide.turn % 2 else _LAYERS
    photos = (_PHOTO, 0) if slide.picture else (0,)
    ways = [partial(_listed, shape, photo) for photo in photos]
    return first_that_fits(slide, [*ways, partial(_listed, _CLOSE, 0)])


__all__ = ["draw_points"]
