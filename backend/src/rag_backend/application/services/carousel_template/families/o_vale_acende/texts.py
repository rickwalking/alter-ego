"""The first slide and the slides with a title and a text."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from rag_backend.application.services.carousel_template.families.kit import (
    NO_CREDIT,
    SLIDE_WIDTH,
    Draw,
    DrawnSlide,
    FamilySlide,
    Place,
    drawing,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Building,
    Stand,
    placed,
)
from rag_backend.application.services.carousel_template.families.scenery.sky import Busy

from .facade import UNDER_EAVES, low_windows, wall
from .lettering import MARGIN, WIDTH, Column, lay, signs
from .photos import board, window
from .stage import one_house, scaled, struck_house, tower_beside, two_houses
from .valley import FOOT, View, ground, sky_of

_TOWERS = frozenset({Building.OFFICE, Building.ANTENNA})
_COLUMN = Column()
_COVER = Column(largest=108, tallest=460)
_NARROW, _TOWER_LEFT = 640, 716
_STRUCK = 740
_LOW = 900
_POSTS = 124
_LEAST_PHOTO = 230


def _column(slide: FamilySlide) -> Column:
    return _COVER if slide.number == 1 else _COLUMN


def _scenic(
    slide: FamilySlide, column: Column, draws: tuple[str, Callable[[View], str]]
) -> DrawnSlide:
    """The texts in the sky over the scene that ``draws`` makes, with its name."""
    name, draw = draws
    words = lay(slide, column)
    view = View(slide, words.end, sky_of(slide))
    markup = drawing(draw(view)) + words.drawn() + signs(slide)
    return DrawnSlide(
        markup, name, {"--ink": f"var(--on-{view.sky})"} | NO_CREDIT, words.fits
    )


def _house(slide: FamilySlide) -> DrawnSlide:
    """One building; a tall one stands beside the texts, as high as the slide."""
    if View(slide, 0, "").scene.building in _TOWERS and slide.number > 1:
        narrow = replace(_COLUMN, width=_NARROW, bottom=_LOW)
        towered = ("torre", lambda view: tower_beside(view, _TOWER_LEFT))
        found = _scenic(slide, narrow, towered)
        if found.fits:
            return found
    return _scenic(slide, _column(slide), ("casa", one_house))


def _struck(slide: FamilySlide) -> DrawnSlide:
    """One building under a flash, where the text speaks of lightning."""
    narrow = replace(_column(slide), width=_STRUCK)
    return _scenic(slide, narrow, ("raio", struck_house))


def _neighbours(slide: FamilySlide) -> DrawnSlide:
    return _scenic(slide, _column(slide), ("vizinhas", two_houses))


def _hillside(slide: FamilySlide) -> DrawnSlide:
    """One building in a sky of the other dark colour."""
    return _scenic(slide, _column(slide), ("encosta", one_house))


def _wall(slide: FamilySlide) -> DrawnSlide:
    """A long text on the front of a house, over a row of windows."""
    words = lay(slide, Column(UNDER_EAVES, FOOT - 24, WIDTH, 80, 420))
    lights = View(slide, 0, "").lights
    color = "sun" if slide.number == 1 else "paper"
    markup = (
        drawing(wall(color) + low_windows(words.end + 60, FOOT - 40, lights))
        + words.drawn()
        + signs(slide)
    )
    ink = {"--ink": f"var(--on-{color})", "--whose": "var(--paper)"}
    return DrawnSlide(markup, "parede", ink | NO_CREDIT, words.fits)


def _board_place(slide: FamilySlide, top: float) -> Place:
    """Where the board stands: in the middle, or at one side of a house."""
    tall = min(560.0, FOOT - _POSTS - top)
    turned = 0.8 if slide.number % 2 else -0.8
    if not _has_house(slide):
        wide = min(860.0, tall * 2.6)
        return Place((SLIDE_WIDTH - wide) / 2, top, wide, tall, turned)
    wide = min(620.0, tall * 2.6)
    left = SLIDE_WIDTH - wide - MARGIN - 6 if slide.number % 2 else MARGIN + 10
    return Place(left, top, wide, tall, turned)


def _has_house(slide: FamilySlide) -> bool:
    """Whether a house stands beside the board, as on every third photo."""
    return slide.turn % len(_WITH_PHOTO) == len(_WITH_PHOTO) - 1


def _house_beside(view: View) -> str:
    """A house half behind the board and half over the edge of the slide."""
    if not _has_house(view.slide):
        return ""
    piece = view.scene.beside
    scale = scaled(piece, FOOT - view.free - 30, 560)
    left = -70 if view.slide.number % 2 else SLIDE_WIDTH - 420
    return placed(piece, Stand(left, FOOT, scale, view.lights, "--pale"))


def _on_board(slide: FamilySlide) -> DrawnSlide:
    """The photo on a board by the road, as large as the texts allow."""
    words = lay(slide, _column(slide))
    place = _board_place(slide, words.end + 74)
    shown = board(slide, place)
    view = View(slide, words.end, sky_of(slide), (Busy(0, SLIDE_WIDTH, words.end),))
    markup = (
        drawing(view.drawn() + _house_beside(view) + shown.behind + ground(slide))
        + shown.photo
        + shown.over
        + words.drawn()
        + signs(slide)
    )
    ink = {"--ink": f"var(--on-{view.sky})"}
    fits = words.fits and (place.height or 0) >= _LEAST_PHOTO
    name = "placa-na-rua" if _has_house(slide) else "placa"
    return DrawnSlide(markup, name, ink | shown.credit, fits)


def _in_window(slide: FamilySlide) -> DrawnSlide:
    """The photo behind the widest window of a house, which fills the slide."""
    words = lay(slide, replace(_COLUMN, top=UNDER_EAVES, bottom=_LOW, largest=80))
    top = words.end + 52
    tall = min(660.0, FOOT - 80 - top)
    shown = window(slide, Place(MARGIN + 84, top, WIDTH - 168, tall))
    markup = (
        drawing(wall("paper")) + shown.photo + shown.over + words.drawn() + signs(slide)
    )
    ink = {"--ink": "var(--on-paper)", "--whose": "var(--paper)"}
    fits = words.fits and tall >= _LEAST_PHOTO
    return DrawnSlide(markup, "janela", ink | shown.credit, fits)


_TURNS: tuple[Draw, ...] = (_house, _neighbours, _hillside)
_WITH_PHOTO: tuple[Draw, ...] = (_on_board, _in_window, _on_board)


def _ways(slide: FamilySlide, usual: Draw) -> tuple[Draw, ...]:
    """How ``slide`` may be drawn, the best way first."""
    struck = not slide.picture and View(slide, 0, "").scene.weather.bolt
    return (_struck, usual, _wall) if struck else (usual, _wall)


def draw_cover(slide: FamilySlide) -> DrawnSlide:
    """The first slide: dusk, one building and nothing lit yet."""
    return first_that_fits(slide, _ways(slide, _on_board if slide.picture else _house))


def draw_text(slide: FamilySlide) -> DrawnSlide:
    """A slide with a title and a text."""
    turns = _WITH_PHOTO if slide.picture else _TURNS
    return first_that_fits(slide, _ways(slide, turns[slide.turn % len(turns)]))


__all__ = ["draw_cover", "draw_text"]
