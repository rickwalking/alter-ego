"""What the narrow capitals have over them and under them: accents and tails.

Measured in the font itself, in type sizes. An accent of Six Caps is a quarter as tall
as its letter, so a line that only counts the capitals runs into the text above it.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

CAPITAL = 0.844
"""How tall a capital is."""

_ABOVE_ALL = 230
"""Unicode's class of the marks that stand over a letter."""

_TALLEST = 0.285
_ACCENTS = {"\u0302": 0.255, "\u0303": 0.16, "\u0308": 0.16, "\u030a": 0.145}
"""The circumflex, tilde, two dots and ring; an acute or a grave is the tallest."""

_TAILS = {"Ç": 0.205, "Q": 0.13, ",": 0.08, ";": 0.08}
_ASCENT, _DESCENT = 1.105, 0.211
"""How far the line box of the browser goes over and under the foot of the letters."""

_LEADING, _APART = 1.22, 0.04


@dataclass(frozen=True)
class Marks:
    """The tallest accent and the longest tail of a text, in type sizes."""

    over: float
    under: float

    @property
    def leading(self) -> float:
        """The line height at which a tail and the accent below it do not meet."""
        return max(_LEADING, CAPITAL + self.over + self.under + _APART)

    def above(self, leading: float) -> float:
        """How far the accents stand out over lines of this height."""
        box = _ASCENT - (_ASCENT + _DESCENT - leading) / 2
        return max(0, CAPITAL + self.over - box)

    def below(self, leading: float) -> float:
        """How far the tails stand out under lines of this height."""
        box = _DESCENT - (_ASCENT + _DESCENT - leading) / 2
        return max(0, self.under - box)


def _over(letter: str) -> float:
    marks = unicodedata.normalize("NFD", letter)[1:]
    return max(
        (
            _ACCENTS.get(each, _TALLEST)
            for each in marks
            if unicodedata.combining(each) == _ABOVE_ALL
        ),
        default=0,
    )


def marks_of(text: str) -> Marks:
    """What ``text`` has over and under its capitals, once it is written in them."""
    said = unicodedata.normalize("NFC", text).upper()
    return Marks(
        max((_over(each) for each in said), default=0),
        max((_TAILS.get(each, 0) for each in said), default=0),
    )


__all__ = ["CAPITAL", "Marks", "marks_of"]
