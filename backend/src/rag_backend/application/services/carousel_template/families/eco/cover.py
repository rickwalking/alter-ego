"""The first slide: the word that is called down the slope comes back up the other."""

from __future__ import annotations

from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    Place,
    Room,
    SetText,
    credit_place,
    drawing,
    first_that_fits,
    fit,
)

from .echoes import Fading, Slope, largest_run, running
from .lettering import MARGIN, TOP, WIDTH, fat, note, plain, tag, title, words
from .ridge import Node, Ridge, crossing
from .scene import Lens, bare, foot_of, rising
from .voice import echo_word

_GAP, _CLEAR = 22, 44
_VALLEY, _FALLS, _CLIMBS = 640, 0.95, -2.1
_LEAST_HILL, _LEAST_PHOTO = 120, 330
_CREDIT, _LINES = 620, 62
"""How wide the credit of a photo is, and how tall both of its lines are."""

_BACK, _LESS = 0.46, 0.68


@dataclass(frozen=True)
class _Said:
    """The texts of the cover at their sizes: the title over the hill, two on it."""

    title: SetText
    body: SetText
    extra: SetText
    foot: float

    @property
    def top(self) -> float:
        """Where the texts on the hill start."""
        between = _GAP if self.body.lines and self.extra.lines else 0
        return self.foot - self.body.height - self.extra.height - between

    @property
    def under_title(self) -> float:
        return TOP + self.title.height

    @property
    def fits(self) -> bool:
        return self.title.fits and self.body.fits and self.extra.fits

    def drawn(self, slide: FamilySlide) -> str:
        """The texts in their places."""
        last = Place(MARGIN, self.foot - self.extra.height, WIDTH)
        return (
            title(slide.heading, self.title, Place(MARGIN, TOP, WIDTH))
            + words(slide.body, self.body, Place(MARGIN, self.top, WIDTH))
            + words(slide.extra, self.extra, last)
        )


def _said(slide: FamilySlide) -> _Said:
    return _Said(
        fit(slide.heading, fat(168), Room(WIDTH, 440)),
        fit(slide.body, plain(46), Room(WIDTH, 260)),
        fit(slide.extra, plain(38), Room(WIDTH, 100)),
        foot_of(slide),
    )


def _slopes(slide: FamilySlide, high: float, low: float) -> Ridge:
    """The line from ``high`` at the left into a valley at ``low`` and up again."""
    return Ridge((
        Node(0, high, 0.1),
        Node(_VALLEY, low, _FALLS, _CLIMBS),
        crossing(slide.number, at_end=True),
    ))


def _called(slide: FamilySlide) -> DrawnSlide:
    """The word down the left slope, and its echo up the right one."""
    said, word = _said(slide), echo_word(slide)
    floor = said.top - _CLEAR
    ridge = _slopes(slide, said.under_title + _CLEAR, floor)
    ground, variables = bare(ridge)
    if word:
        down = Slope(ridge, MARGIN - 36, _VALLEY)
        size = largest_run(word, down, floor + 10)
        up = Slope(ridge, _VALLEY + 84, SLIDE_WIDTH - 20)
        name = f"echo-{slide.number}"
        ground += drawing(
            running(word, down, Fading(size, 1, 1, name))
            + running(word, up, Fading(size * _BACK, _LESS, 4, f"{name}-back"))
        )
    else:
        ground += rising(ridge, said.under_title)
    markup = ground + said.drawn(slide) + tag() + note(slide)
    fits = said.fits and floor - ridge.highest() >= _LEAST_HILL
    return DrawnSlide(markup, "chamado", variables, fits)


def _seen(slide: FamilySlide) -> DrawnSlide:
    """A photo in the hill, and the word along the line under it."""
    said, word = _said(slide), echo_word(slide)
    front = Ridge((
        Node(0, said.top - 190, 0),
        Node(SLIDE_WIDTH * 0.55, said.top - _CLEAR - 110, 0.1),
        crossing(slide.number, at_end=True),
    ))
    ridge = _slopes(slide, said.under_title + _CLEAR, said.under_title + 200)
    shown, variables = Lens(ridge, front).drawn(slide.picture)
    variables |= credit_place(0, front.highest(0, _CREDIT) - _LINES, _CREDIT)
    if word:
        along = Slope(front, MARGIN, SLIDE_WIDTH - 20)
        shown += drawing(running(word, along, Fading(110, 0.72, 5, "echo-photo")))
    markup = shown + said.drawn(slide) + tag() + note(slide)
    tall = front.highest(0, _VALLEY) - ridge.highest(0, _VALLEY)
    return DrawnSlide(markup, "chamado", variables, said.fits and tall >= _LEAST_PHOTO)


def _without(slide: FamilySlide) -> DrawnSlide:
    return _called(replace(slide, picture=None))


def draw_cover(slide: FamilySlide) -> DrawnSlide:
    """The first slide."""
    ways = (_seen, _without) if slide.picture else (_called,)
    return first_that_fits(slide, ways)


__all__ = ["draw_cover"]
