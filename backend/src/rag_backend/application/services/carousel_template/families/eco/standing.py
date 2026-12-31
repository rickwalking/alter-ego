"""Narrow capitals that stand on the hill line, each as tall as the sky over it."""

from __future__ import annotations

import html
import unicodedata
from dataclasses import dataclass

from .lettering import TALL
from .ridge import Ridge

_SIZE = 100
_CAPITAL, _ACCENT, _TAIL = 0.844, 0.17, 0.205
"""How tall a capital is, and what an accent adds over it or a tail under it."""

_ABOVE_ALL = 230
"""Unicode's class of the marks that stand over a letter."""

_UNDER = frozenset("QÇ,;")
_WIDEST_SHAPE = 1.5
"""How much wider than drawn a letter may be before it looks pressed."""

_FADES = (1, 0.5, 0.26, 0.14)
_CLEAR = 16
_TRIM = 0.032
"""The white at the end of a letter's own width."""


@dataclass(frozen=True)
class Stand:
    """Where the letters stand: between two sides, from a height down to the line."""

    ridge: Ridge
    left: float
    right: float
    top: float
    clear: float = _CLEAR
    over: float = 24

    def under(self, left: float, right: float) -> float:
        """How tall a letter between both can be."""
        return self.ridge.highest(left, right) - self.clear - self.top

    @property
    def least(self) -> float:
        """How tall the shortest letter is."""
        return self.under(self.left, self.right)

    @property
    def middle(self) -> float:
        """How tall the letters are at half of the way, near enough."""
        steps = [self.left + (self.right - self.left) * at / 8 for at in range(9)]
        return sum(self.under(each, each) for each in steps) / len(steps)


@dataclass(frozen=True)
class _Setting:
    """How wide all letters are drawn, and how far an accent may rise."""

    wide: float
    over: float


def _parts(letter: str) -> tuple[float, float]:
    """What a letter has over the capitals and under their foot, in type sizes."""
    marks = unicodedata.normalize("NFD", letter)[1:]
    has_accent = any(unicodedata.combining(each) == _ABOVE_ALL for each in marks)
    return (_ACCENT if has_accent else 0, _TAIL if letter in _UNDER else 0)


def _letter(letter: str, box: tuple[float, float, float], place: _Setting) -> str:
    """One letter in ``box``: its left, its top and its height.

    An accent may rise over the box as far as the place lets it.
    """
    left, top, height = box
    over, under = _parts(letter)
    rise = min(place.over, height * over / _CAPITAL)
    top, height, wide = top - rise, height + rise, place.wide
    tall = height / ((over + _CAPITAL + under) * _SIZE)
    foot = top + (over + _CAPITAL) * _SIZE * tall
    return (
        f'<text transform="translate({left:.1f} {foot:.1f}) '
        f'scale({wide:.3f} {tall:.3f})">{html.escape(letter)}</text>'
    )


def _copies(text: str, stand: Stand) -> int:
    """How often the words are said so that no letter is pressed flat."""
    room, tall = stand.right - stand.left, stand.middle / _CAPITAL
    for times in range(1, len(_FADES)):
        said = " ".join([text] * times)
        if room / max(TALL.width(said) * tall, 1) <= _WIDEST_SHAPE:
            return times
    return len(_FADES)


def standing(text: str, stand: Stand) -> str:
    """``text`` across the whole place, said again and paler where it is short."""
    said = text.upper()
    times = _copies(said, stand)
    whole = TALL.width(" ".join([said] * times)) - _TRIM
    wide = (stand.right - stand.left) / (whole * _SIZE)
    setting = _Setting(wide, stand.over)
    left, drawn = stand.left, []
    for fade in _FADES[:times]:
        letters = []
        for letter in said:
            step = TALL.width(letter) * _SIZE * wide
            if not letter.isspace():
                tall = stand.under(left, left + step)
                letters.append(_letter(letter, (left, stand.top, tall), setting))
            left += step
        left += TALL.width(" ") * _SIZE * wide
        shade = "" if fade == 1 else f' opacity="{fade}"'
        drawn.append(f'<g class="shout"{shade}>{"".join(letters)}</g>')
    return "".join(drawn)


__all__ = ["Stand", "standing"]
