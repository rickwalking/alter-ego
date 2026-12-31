"""The hill, what is seen of a photo between two hill lines, and the texts on it."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    NO_CREDIT,
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    FamilySlide,
    Picture,
    Place,
    Room,
    SetText,
    credit_place,
    drawing,
    fit,
    floor_of,
    picture_block,
)

from .lettering import MARGIN, WIDTH, plain, words
from .ridge import Node, Ridge, ridge_of

SHAPE = "--shape"
"""The CSS variable with the outline of the hill a photo is seen through."""

_FOOT, _FOOT_OVER_STRIP = 66, 34
_CREDIT, _CREDIT_WIDTH = 62, 620
_WAVES = (0.7, 0.56, 0.45, 0.36, 0.29, 0.23, 0.18, 0.14, 0.11, 0.08)
_WAVE, _CLEAR = 50, 34
_UP, _DOWN = "up", "down"


def foot_of(slide: FamilySlide) -> float:
    """Where the last text of a slide ends."""
    has_strip = bool(slide.source or slide.notice)
    return floor_of(slide) - (_FOOT_OVER_STRIP if has_strip else _FOOT)


@dataclass(frozen=True)
class LowText:
    """The text on the hill, at the foot of the slide."""

    laid: SetText
    foot: float

    @property
    def top(self) -> float:
        return self.foot - self.laid.height

    def drawn(self, text: str) -> str:
        """The text, ending at the foot."""
        return words(text, self.laid, Place(MARGIN, self.top, WIDTH))


def low_text(slide: FamilySlide, tall: float, largest: int = 46) -> LowText:
    """The body of ``slide`` in at most ``tall`` pixels."""
    laid = fit(slide.body, plain(largest), Room(WIDTH, tall))
    return LowText(laid, foot_of(slide))


def hill(ridge: Ridge) -> str:
    """The ground under the line."""
    return drawing(ridge.ground("ground"))


def _waves(ridge: Ridge, name: str, room: tuple[float, float]) -> str:
    """The line said again, each time further off, as far as ``room`` goes.

    What rises is cut off at its end; what sinks is drawn whole or not at all.
    """
    step = _WAVE if name == _DOWN else -_WAVE
    again = [(ridge.lowered(step * turn), fade) for turn, fade in enumerate(_WAVES, 1)]
    lines = (
        (line.pieces(*room), fade)
        for line, fade in again
        if name == _UP or line.lowest() <= room[1]
    )
    return drawing(
        "".join(
            f'<path class="wave {name}" opacity="{fade}" d="{line}"/>'
            for line, fade in lines
            if line
        )
    )


def rising(ridge: Ridge, end: float) -> str:
    """Sound that rises from the line into the sky, up to the texts that end there."""
    return _waves(ridge, _UP, (end + _CLEAR, SLIDE_HEIGHT))


def sinking(ridge: Ridge, start: float) -> str:
    """Sound that sinks into the ground, down to the texts that start there."""
    return _waves(ridge, _DOWN, (0, start - _CLEAR))


@dataclass(frozen=True)
class Lens:
    """The place of a photo: between the hill line and a lower one."""

    ridge: Ridge
    front: Ridge

    def drawn(self, picture: Picture | None) -> tuple[str, dict[str, str]]:
        """The photo with the front hill over its foot, and the variables of both."""
        top, foot = self.ridge.highest(), self.front.lowest()
        place = Place(0, top, SLIDE_WIDTH, foot - top)
        shown = picture_block(picture, place, "cut") + hill(self.front)
        return shown, {SHAPE: self.ridge.cut(top)} | self._credit()

    def _credit(self) -> dict[str, str]:
        """In the middle of the photo, under the line that ends the sky."""
        left = (SLIDE_WIDTH - _CREDIT_WIDTH) / 2
        sides = left, left + _CREDIT_WIDTH
        top = min(self.ridge.lowest(*sides), self.front.lowest(*sides) - _CREDIT)
        return credit_place(left, top, _CREDIT_WIDTH)


def arch(number: int, top: float) -> Ridge:
    """A hill that rises to ``top`` between both crossings, for a photo in it."""
    return ridge_of(number, [Node(SLIDE_WIDTH / 2, top, 0)])


def bare(ridge: Ridge) -> tuple[str, dict[str, str]]:
    """The hill without a photo."""
    return hill(ridge), dict(NO_CREDIT)


def seen_through(
    picture: Picture | None, ridge: Ridge, front: Ridge
) -> tuple[str, dict[str, str]]:
    """The photo between both lines, or without one the hill alone."""
    return Lens(ridge, front).drawn(picture) if picture else bare(front)


__all__ = [
    "SHAPE",
    "Lens",
    "LowText",
    "arch",
    "bare",
    "foot_of",
    "hill",
    "low_text",
    "rising",
    "seen_through",
    "sinking",
]
