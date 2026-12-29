"""What a design family gets for each slide, and what it gives back.

A family draws the inside of a slide and nothing else: the page, the fonts, what a
person changed in the editor and the checks of the export are the same for all of them.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum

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

    ``turn`` counts the slides of the same kind before it, so that a family can change
    the composition. ``order`` numbers the slides that argue one after another; None is
    one that is no part of that row.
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
    turn: int = 0
    order: int | None = None


@dataclass(frozen=True)
class DrawnSlide:
    """The inside of a slide, the name of its composition and its own CSS variables."""

    markup: str
    composition: str
    variables: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SlideFamily:
    """A design family: its name, fonts, colours, stylesheet and how it draws."""

    name: str
    fonts: tuple[FamilyName, ...]
    palette: tuple[str, ...]
    css: str
    draw: Callable[[FamilySlide], DrawnSlide]


__all__ = [
    "DrawnSlide",
    "FamilySlide",
    "Picture",
    "Point",
    "Quote",
    "SlideFamily",
    "SlideKind",
]
