"""A palette colour that can be read as text over a shaded picture.

A colour that is too close to what lies behind it moves towards the text colour, just as
far as it needs, so a deck keeps its own colours.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.theme_mode import (
    relative_luminance,
)

LIGHT_INK, DARK_INK = "#ffffff", "#16181d"
READABLE = 4.9
READABLE_LARGE = 3.3
"""A little over the 4.5 and 3 of the rule: a shade is thinner where it starts."""

_WHITE, _BLACK = "#ffffff", "#000000"
_FLARE = 0.05
_STEPS = 20


def mixed(color: str, other: str, share: float) -> str:
    """``color`` with ``share`` of ``other`` in it."""
    first, second = bytes.fromhex(color.lstrip("#")), bytes.fromhex(other.lstrip("#"))
    mixed = (
        round(a * (1 - share) + b * share) for a, b in zip(first, second, strict=True)
    )
    return f"#{bytes(mixed).hex()}"


def contrast_of(first: str, second: str) -> float:
    """How far apart two colours are, from 1 to 21, as WCAG counts it."""
    low, high = sorted((relative_luminance(first), relative_luminance(second)))
    return (high + _FLARE) / (low + _FLARE)


def best_ink(colors: Sequence[str]) -> str:
    """Black or white, whichever is easier to read on every one of ``colors``."""
    return max(
        (LIGHT_INK, DARK_INK),
        key=lambda ink: min(contrast_of(ink, color) for color in colors),
    )


def faded(color: str, percent: float) -> str:
    """``color`` as CSS, with ``percent`` of its strength."""
    red, green, blue = bytes.fromhex(color.removeprefix("#"))
    return f"rgba({red},{green},{blue},{percent / 100:g})"


@dataclass(frozen=True)
class ShadedPicture:
    """Any picture under a shade of ``background``, and the text colour over it."""

    background: str
    shade: float
    ink: str

    def readable(self, color: str, contrast: float) -> str:
        """``color``, or the nearest one that reaches ``contrast`` on any picture."""
        behind = [
            mixed(self.background, picture, 1 - self.shade)
            for picture in (_WHITE, _BLACK)
        ]
        for step in range(_STEPS):
            seen = mixed(color, self.ink, step / _STEPS)
            if all(contrast_of(seen, each) >= contrast for each in behind):
                return seen
        return self.ink


__all__ = [
    "DARK_INK",
    "LIGHT_INK",
    "READABLE",
    "READABLE_LARGE",
    "ShadedPicture",
    "best_ink",
    "contrast_of",
    "faded",
    "mixed",
]
