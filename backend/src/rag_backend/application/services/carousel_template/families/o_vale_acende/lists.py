"""A list on the front of a house, where each point has its window."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    NO_CREDIT,
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    ItemSizes,
    Place,
    Room,
    drawing,
    first_that_fits,
    fit,
    listed,
)
from rag_backend.application.services.carousel_template.families.scenery.choice import (
    sills_of,
)

from .facade import FRAME, SHUTTER, UNDER_EAVES, Window, wall
from .lettering import MARGIN, SMALLEST_PLAIN, WIDTH, Column, Words, lay, plain, signs
from .photos import Shown, panes
from .valley import FOOT

_PAD = 16
"""What is free between two points, half over and half under a window."""

_LARGEST_WINDOW, _LEAST_WINDOW = 268, 92
_BESIDE = 40
_SIZES = (
    *((title, title - 2) for title in (46, 44, 42, 40, 38, 36)),
    (34, 34),
)
_CREDIT_ROOM = 80
_LEAST_ROWS = (200, 176, 150, 134, 118, 100)
"""What each point is sure to get, from much to little."""


@dataclass(frozen=True)
class _Rows:
    """The points at one size: the windows, the column of texts and what they take."""

    slide: FamilySlide
    top: float
    row: float
    side: float
    sizes: ItemSizes
    fits: bool

    @property
    def left(self) -> float:
        """Where the texts begin: beside the open shutter of a window."""
        if not self.side:
            return MARGIN
        return MARGIN + self.side * (1 + 2 * SHUTTER / FRAME) + _BESIDE

    @property
    def window_left(self) -> float:
        return MARGIN + self.side * SHUTTER / FRAME

    def window_top(self, at: int) -> float:
        return self.top + at * self.row + (self.row - self.side) / 2

    def drawn(self) -> str:
        """The texts of the points, one beside each window."""
        name = "summary" if self.slide.turn % 2 == 0 else "steps"
        items = "".join(
            f'<div class="feature-item" style="height:{self.row:.0f}px"><div>'
            f"{listed(point, self.sizes, {})}</div></div>"
            for point in self.slide.points
        )
        place = Place(self.left, self.top, SLIDE_WIDTH - MARGIN - self.left)
        return (
            f'<div class="points {name}" data-block '
            f'data-room="{self.row * len(self.slide.points):.0f}" '
            f'style="{place.css()}">{items}</div>'
        )


def _tallest(slide: FamilySlide, sizes: tuple[int, int], width: float) -> float:
    """What the longest point takes at ``sizes``."""
    title, body = (plain(size, size) for size in sizes)
    endless = Room(width, 9_999)
    laid = [
        (fit(point.title, title, endless), fit(point.body, body, endless))
        for point in slide.points
    ]
    if any(not (one.fits and two.fits) for one, two in laid):
        return 9_999
    return max((one.height + two.height for one, two in laid), default=0) + _PAD


def _rows(slide: FamilySlide, top: float, bottom: float) -> _Rows:
    """The largest windows and texts for which there is room."""
    count = max(1, len(slide.points))
    row = min((bottom - top) / count, 306)
    start = top + min(40.0, (bottom - top - row * count) / 2)
    side = min(_LARGEST_WINDOW, row - 26)
    found = _Rows(slide, start, row, side, ItemSizes(*_SIZES[-1]), fits=False)
    for part in (1, 0.8, 0.62, 0):
        tried = replace(found, side=side * part)
        if 0 < tried.side < _LEAST_WINDOW:
            continue
        width = SLIDE_WIDTH - MARGIN - tried.left
        for sizes in _SIZES:
            if _tallest(slide, sizes, width) <= row:
                return replace(tried, sizes=ItemSizes(*sizes), fits=True)
    return replace(found, side=0, fits=not slide.points)


def _about(slide: FamilySlide) -> list[str]:
    """The text of each point as it was written first, the same in every language."""
    lines = "".join(slide.subjects[slide.number - 1 : slide.number]).split("\n")[1:]
    points = [f"{point.title} {point.body}" for point in slide.points]
    return lines[: len(points)] if len(lines) >= len(points) else points


def _windows(rows: _Rows, *, are_lit: bool) -> str:
    """One window for each point, with what the point is about on its sill."""
    if not rows.side:
        return ""
    return "".join(
        Window(
            rows.window_left, rows.window_top(at), rows.side, sill, is_lit=are_lit
        ).drawn()
        for at, sill in enumerate(sills_of(_about(rows.slide)))
    )


def _shared(slide: FamilySlide, bottom: float) -> tuple[Words, _Rows]:
    """The headline and the points, which share the wall until both of them fit."""
    for least in _LEAST_ROWS:
        most = bottom - 24 - least * len(slide.points)
        words = lay(slide, Column(UNDER_EAVES, most, WIDTH, 78, 260))
        rows = _rows(slide, words.end + 24, bottom)
        if words.fits and rows.fits:
            break
    return words, rows


def _photo(rows: _Rows) -> Shown:
    """The photo behind a hole in the wall for every point."""
    holes = [
        Place(MARGIN + 12, rows.window_top(at) + 6, rows.side * 1.24, rows.side - 12)
        for at in range(len(rows.slide.points))
    ]
    return panes(rows.slide, holes, "paper")


def _front(slide: FamilySlide) -> DrawnSlide:
    """The front of the house with its windows, or with a photo behind them."""
    words, rows = _shared(slide, FOOT - (_CREDIT_ROOM if slide.picture else 12))
    are_lit = slide.turn > 0 or slide.number * 2 > slide.total
    if slide.picture and rows.side and slide.points:
        shown = _photo(rows)
    else:
        shown = Shown(_windows(rows, are_lit=are_lit), "", "", dict(NO_CREDIT))
    markup = (
        drawing(wall("paper") + shown.behind)
        + shown.photo
        + shown.over
        + words.drawn()
        + rows.drawn()
        + signs(slide)
    )
    name = "janelas-abertas" if are_lit else "janelas-fechadas"
    ink = {"--ink": "var(--on-paper)", "--whose": "var(--paper)"}
    return DrawnSlide(markup, name, ink | shown.credit, words.fits and rows.fits)


def draw_points(slide: FamilySlide) -> DrawnSlide:
    """The list; its windows are dark on the first one and lit on those after it.

    The photo gives way to texts that need the room of its author.
    """
    return first_that_fits(slide, (_front, _without_photo))


def _without_photo(slide: FamilySlide) -> DrawnSlide:
    return _front(replace(slide, picture=None))


__all__ = ["SMALLEST_PLAIN", "draw_points"]
