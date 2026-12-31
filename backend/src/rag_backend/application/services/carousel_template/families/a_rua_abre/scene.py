"""One slide being composed: its shop, its photo and the parts every shop has."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_WIDTH,
    DrawnSlide,
    FamilySlide,
    credit_place,
    drawing,
)
from rag_backend.application.services.carousel_template.families.scenery.choice import (
    sills_of,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Sill,
)

from .front import inner, photo
from .lettering import MARGIN, ground_free, on_the_ground
from .street import FOOT, street
from .trades import is_about_food, ware_of
from .wares import Spot, Ware, stand

_ON_PHOTO = 90
"""How much of a photo must be free for the name of its author."""

_NOT_ON_A_SHELF = frozenset({Sill.PERSON, Sill.COINS})
"""Nobody lives on a shelf, and piles of coins would look like amounts."""

_FOOD = frozenset({Sill.PAN, Sill.CUP})

_NEAR = 1284
"""The foot of a thing that stands on the pavement, over the source."""


@dataclass(frozen=True)
class Parts:
    """What a composition is made of: ``wall`` is behind a photo, ``front`` on it."""

    top: float
    """Where the opening of the shop begins."""

    wall: str
    front: str
    texts: str
    fits: bool
    covered: float = FOOT
    """Where the first board over the opening begins."""

    is_narrow: bool = False
    """Whether the photo is seen at the sides of that board too."""


def ware_on(slide: FamilySlide) -> Ware:
    """What the shop of the slide works with."""
    return ware_of(slide.subjects, (slide.number, max(slide.total, slide.number)))


def small_things(texts: Sequence[str], count: int) -> list[Sill]:
    """What stands on the shelves: what ``texts`` name, or something of any shop."""
    kept_out = _NOT_ON_A_SHELF if is_about_food(texts) else _NOT_ON_A_SHELF | _FOOD
    offered = sills_of([" ".join(texts)] * (count + len(kept_out)))
    return [each for each in offered if each not in kept_out][:count]


def on_pavement(slide: FamilySlide, tall: float) -> tuple[str, float, float]:
    """The thing of the shop before it, beside the words: its left edge and its top."""
    ware, left = ware_on(slide), ground_free(slide)
    spot = Spot((left + SLIDE_WIDTH - 36) / 2, _NEAR, SLIDE_WIDTH - 36 - left, tall)
    wide, high = spot.size(ware)
    return stand(ware, spot), spot.middle - wide / 2, _NEAR - high


def shop(slide: FamilySlide, name: str, parts: Parts) -> DrawnSlide:
    """The slide with its shop, ``name`` is what the composition is called."""
    top = parts.top
    window, credit = "", credit_place(560, 1226, 450)
    if slide.picture:
        is_seen = parts.covered - inner(top).top >= _ON_PHOTO
        whole = parts.is_narrow or not is_seen
        window = photo(slide, top, FOOT if whole else parts.covered + 24)
        if is_seen:
            credit = credit_place(MARGIN + 34, top + 38, 600)
    markup = (
        drawing(street(slide) + parts.wall)
        + window
        + drawing(parts.front)
        + parts.texts
        + on_the_ground(slide)
    )
    return DrawnSlide(markup, name, credit, parts.fits)


__all__ = ["Parts", "on_pavement", "shop", "small_things", "ware_on"]
