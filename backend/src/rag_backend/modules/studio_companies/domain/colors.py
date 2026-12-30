"""Every color of the slides from the two a person chose, always readable.

The names are the ones of the slide template. A chosen color that would make a text hard
to read moves towards black or white, only as far as it needs.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from rag_backend.modules.studio_companies.domain.answers import StudioColors

_WHITE, _BLACK, _PENCIL = "#ffffff", "#000000", "#f2c53d"
_READABLE, _EASY = 4.6, 7.0
_STEPS = 40
_DEEPEST_INK = 0.45
"""How far the ink gives way, so that the chosen accent keeps its strength."""
_FLARE = 0.05
_LINEAR_BELOW, _LINEAR_SLOPE, _CURVE_SHIFT, _CURVE = 0.03928, 12.92, 0.055, 2.4
_WEIGHTS = (0.2126, 0.7152, 0.0722)


def _parts(color: str) -> tuple[int, ...]:
    return tuple(bytes.fromhex(color.removeprefix("#")))


def mixed(color: str, other: str, share: float) -> str:
    """``color`` with ``share`` of ``other`` in it."""
    pairs = zip(_parts(color), _parts(other), strict=True)
    values = (round(one * (1 - share) + two * share) for one, two in pairs)
    return f"#{bytes(values).hex()}"


def _linear(value: int) -> float:
    share = value / 255
    if share <= _LINEAR_BELOW:
        return share / _LINEAR_SLOPE
    return float(((share + _CURVE_SHIFT) / (1 + _CURVE_SHIFT)) ** _CURVE)


def _light(color: str) -> float:
    pairs = zip(_WEIGHTS, _parts(color), strict=True)
    return sum(weight * _linear(value) for weight, value in pairs)


def contrast(first: str, second: str) -> float:
    """How far apart two colors are, from 1 to 21, as WCAG counts it."""
    low, high = sorted((_light(first), _light(second)))
    return (high + _FLARE) / (low + _FLARE)


def _moved(color: str, towards: str, enough: Callable[[str], bool]) -> str:
    """The first step from ``color`` to ``towards`` that is ``enough``."""
    steps = (mixed(color, towards, step / _STEPS) for step in range(_STEPS + 1))
    return next((step for step in steps if enough(step)), towards)


@dataclass(frozen=True)
class SlideColors:
    """The palette and the shades of the slide template."""

    palette: dict[str, str]
    shades: dict[str, str]


def slide_colors(chosen: StudioColors) -> SlideColors:
    """The slides' colors: the main one writes, the accent fills."""
    light = mixed(chosen.main, _WHITE, 0.93)
    second = mixed(chosen.main, _WHITE, 0.78)
    paper = mixed(chosen.main, _WHITE, 0.98)
    readable = _moved(
        chosen.main,
        _BLACK,
        lambda color: (
            contrast(color, second) >= _READABLE and contrast(color, light) >= _EASY
        ),
    )
    ink = _moved(
        readable,
        mixed(readable, _BLACK, _DEEPEST_INK),
        lambda color: contrast(color, chosen.accent) >= _READABLE,
    )
    accent = _moved(chosen.accent, _WHITE, lambda c: contrast(c, ink) >= _READABLE)
    pencil = _moved(
        mixed(chosen.accent, _PENCIL, 0.6),
        _WHITE,
        lambda color: contrast(color, ink) >= _READABLE,
    )
    accent_text = _moved(
        chosen.accent, _BLACK, lambda color: contrast(color, second) >= _READABLE
    )
    return SlideColors(
        palette={
            "goiaba": accent,
            "mata": ink,
            "ceu": second,
            "louca": light,
            "etiqueta": paper,
            "lapis": pencil,
        },
        shades={
            "goiaba_funda": mixed(accent, ink, 0.25),
            "goiaba_texto": accent_text,
            "mata_clara": mixed(ink, _WHITE, 0.12),
            "ceu_fundo": mixed(second, ink, 0.25),
            "lapis_fundo": mixed(pencil, ink, 0.2),
        },
    )


__all__ = ["SlideColors", "contrast", "mixed", "slide_colors"]
