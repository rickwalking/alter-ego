"""What a design family gets for each slide, and what it gives back.

A family draws the inside of a slide and nothing else: the page, the fonts, what a
person changed in the editor and the checks of the export are the same for all of them.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from rag_backend.application.services.carousel_template.families.brand import Tones
from rag_backend.application.services.carousel_template.identity import SlideIdentity
from rag_backend.domain.slide_fonts import FamilyName


class SlideKind(StrEnum):
    """What a slide has to show; a family draws every kind."""

    COVER = "cover"
    TEXT = "text"
    POINTS = "points"
    NUMBERS = "numbers"
    QUOTE = "quote"
    CLOSING = "closing"


@dataclass(frozen=True)
class Point:
    """One item of a list; ``title`` is the number of a slide of numbers."""

    title: str
    body: str = ""
    detail: str = ""


@dataclass(frozen=True)
class Quote:
    """Words of somebody else, and who said them."""

    words: str
    author: str = ""


@dataclass(frozen=True)
class Picture:
    """The picture of a slide. A screenshot is shown whole, with where it is from."""

    src: str
    alt: str = ""
    is_whole: bool = False
    credit: str = ""


@dataclass(frozen=True)
class FamilySlide:
    """One slide to draw: its words, its picture and its place in the deck.

    ``number`` is its place among the ``total`` slides of the deck. ``turn`` counts the
    slides of the same kind before it, so that a family can change
    the composition. ``source`` is the name of the source a slide gives, which every
    composition has a place for. ``order`` numbers the slides that argue one after
    another; None is one that is no part of that row. ``notice`` is what a company
    has to say on the last slide, and ``is_logo`` tells that its picture is no face.
    ``photo_only`` is a slide nobody makes a picture for: only a photo can go there.
    ``identity`` is who signs the carousel, on every slide. ``subjects`` are the texts
    of all slides in the language the carousel was written in, the same in every version
    of it: what a family draws after them does not change with the language. The first
    line of each is what the slide says, and every item has a line after it.
    """

    kind: SlideKind
    heading: str = ""
    body: str = ""
    extra: str = ""
    points: tuple[Point, ...] = ()
    quote: Quote | None = None
    picture: Picture | None = None
    identity: SlideIdentity | None = None
    language: str = ""
    source: str = ""
    number: int = 1
    total: int = 1
    turn: int = 0
    order: int | None = None
    notice: str = ""
    is_logo: bool = False
    photo_only: bool = False
    subjects: tuple[str, ...] = ()


@dataclass(frozen=True)
class DrawnSlide:
    """The inside of a slide, the name of its composition and its own CSS variables.

    ``fits`` is False where a text is too long even at its smallest size: the export
    then refuses the slide and names it.
    """

    markup: str
    composition: str
    variables: Mapping[str, str] = field(default_factory=dict)
    fits: bool = True


Draw = Callable[[FamilySlide], DrawnSlide]


def first_that_fits(slide: FamilySlide, ways: Sequence[Draw]) -> DrawnSlide:
    """``slide`` in the first of ``ways`` in which its texts fit, or in the last."""
    drawn = ways[0](slide)
    for way in ways[1:]:
        if drawn.fits:
            break
        drawn = way(slide)
    return drawn


@dataclass(frozen=True)
class SlideFamily:
    """A design family: its name, fonts, colours, stylesheet and how it draws.

    ``tones`` gives the variables of ``css`` in the colours of a company.
    """

    name: str
    fonts: tuple[FamilyName, ...]
    palette: tuple[str, ...]
    css: str
    draw: Draw
    tones: Tones


__all__ = [
    "Draw",
    "DrawnSlide",
    "FamilySlide",
    "Picture",
    "Point",
    "Quote",
    "SlideFamily",
    "SlideKind",
    "first_that_fits",
]
