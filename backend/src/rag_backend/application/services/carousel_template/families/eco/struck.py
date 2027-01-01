"""A rule that is no longer in force, struck out by hand."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Place,
    Room,
    drawing,
    fit,
)

from .lettering import MARGIN, TOP, WIDTH, fat, note, tag, title
from .ridge import Node, Ridge, ridge_of
from .scene import bare, low_text
from .standing import Stand, standing
from .voice import struck_rule

_ROWS = (0.45, 0.32, 0.23)
"""How much of the wall each line takes: the rule fades as it is said again."""

_BETWEEN, _LEAST_WALL = 30, 180
_HAND = (
    (-0.02, 0.86), (0.13, 0.1), (0.24, 0.97), (0.37, 0.02), (0.47, 0.8),
    (0.6, 0.16), (0.7, 1.02), (0.83, 0.06), (0.9, 0.74), (1.02, 0.2),
)  # fmt: skip
"""One stroke to and fro, uneven as a hand draws it, in shares of the wall."""


def _wall(rule: str, top: float, foot: float) -> str:
    """The rule line under line, each lower than the one before it."""
    room = foot - top - _BETWEEN * (len(_ROWS) - 1)
    drawn, start = "", top
    for share in _ROWS:
        end = start + room * share
        level = Ridge((Node(0, end), Node(SLIDE_WIDTH, end)))
        drawn += standing(
            rule, Stand(level, MARGIN, SLIDE_WIDTH - MARGIN, start, 0, 16)
        )
        start = end + _BETWEEN
    return f'<g class="struck">{drawn}</g>'


def _stroke(top: float, foot: float) -> str:
    """One thick line over all of the wall."""
    points = "L".join(
        f"{MARGIN + WIDTH * across:.0f} {top + (foot - top) * down:.0f}"
        for across, down in _HAND
    )
    return f'<path class="strike" d="M{points}"/>'


def draw_struck(slide: FamilySlide) -> DrawnSlide:
    """The rule again and again under the hill line, and one stroke over all of it."""
    laid = fit(slide.heading, fat(118), Room(WIDTH, 400))
    text = low_text(slide, 330)
    end = TOP + laid.height
    middle = Node(SLIDE_WIDTH * 0.46, min(end + 110, 640), 0)
    ridge = ridge_of(slide.number, [middle])
    top, foot = ridge.lowest(MARGIN, SLIDE_WIDTH - MARGIN) + 50, text.top - 62
    shown, variables = bare(ridge)
    markup = (
        shown
        + drawing(_wall(struck_rule(slide), top, foot) + _stroke(top, foot))
        + title(slide.heading, laid, Place(MARGIN, TOP, WIDTH))
        + text.drawn(slide.body)
        + tag()
        + note(slide)
    )
    fits = laid.fits and text.laid.fits and foot - top >= _LEAST_WALL
    return DrawnSlide(markup, "riscado", variables, fits)


__all__ = ["draw_struck"]
