"""The colours of a company, as a design family uses them.

A family is drawn for its own colours. For a company each of them is replaced by one of
the company's that has the same task. They are picked by what they look like, not by
their name, so any profile will do. A colour that would make a text hard to read moves
towards black or white, just as far as it needs.
"""

from __future__ import annotations

import colorsys
import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.readable_color import (
    contrast_of,
    mixed,
)
from rag_backend.application.services.carousel_template.theme_mode import (
    relative_luminance,
)
from rag_backend.domain.constants.visual_templates import ETIQUETA_ACCENT
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_profile

WHITE, BLACK = "#ffffff", "#000000"
_STEPS = 50
_BRIGHT, _MIDDLE, _PALE = 0.4, 0.2, 0.6
"""How light a colour is that is called bright, of middle strength or pale."""

_SAME = 40.0
"""Two colours this close, from 0 to 442, look like one."""

_TINT, _PALE_TINT, _LIFT = 0.55, 0.78, 0.17
_SAME_HUE, _LOUD_ENOUGH = 20 / 360, 0.3
_FULL = 255

Rule = Callable[[str], bool]


@dataclass(frozen=True)
class Brand:
    """A company's colours by what they can do.

    ``deep`` is a dark ground, ``bright`` a loud light one, ``strong`` a loud dark one,
    ``accent`` the same colour where it lies on a dark ground, ``pale`` a soft light one
    and ``paper`` the lightest. ``own`` is the accent as the company gave it, where its
    profile says which one that is, else ``bright`` or, for a mere tint, ``accent``.
    ``is_first_edition`` is a carousel made before the designs were drawn anew: it keeps
    the colours it was made with.
    """

    deep: str
    bright: str
    strong: str
    accent: str
    pale: str
    paper: str
    own: str
    is_first_edition: bool = False


Tones = Callable[[Brand], Mapping[str, str]]
"""The CSS variables of a family in the colours of a company."""


def _parts(color: str) -> tuple[int, ...]:
    return tuple(bytes.fromhex(color.removeprefix("#")))


def _loud(color: str) -> int:
    """How far a colour is from grey."""
    parts = _parts(color)
    return max(parts) - min(parts)


def _apart(first: str, second: str) -> float:
    return math.dist(_parts(first), _parts(second))


def _loudest(colors: Iterable[str], least: float, most: float = 1) -> str | None:
    """The loudest colour that is as light as asked; None without one."""
    fitting = [each for each in colors if least <= relative_luminance(each) <= most]
    return max(fitting, key=lambda each: (_loud(each), each), default=None)


def _least_alike(colors: Iterable[str], deep: str, bright: str) -> str | None:
    """The loud colour that looks least like the two others; None when all do."""

    def weight(color: str) -> float:
        return _loud(color) * _parted(color, deep, bright)

    found = max(colors, key=lambda each: (weight(each), each), default=None)
    is_new = found is not None and _parted(found, deep, bright) >= _SAME
    return found if is_new else None


def _hue(color: str) -> tuple[float, float, float]:
    return colorsys.rgb_to_hls(*(part / _FULL for part in _parts(color)))


def _lifted(color: str) -> str:
    """The same colour, lighter."""
    hue, light, full = _hue(color)
    parts = colorsys.hls_to_rgb(hue, min(1, light + _LIFT), full)
    return f"#{bytes(round(part * _FULL) for part in parts).hex()}"


def _strong(colors: Iterable[str], deep: str, bright: str) -> str:
    """A second loud colour for dark grounds.

    One of the hue of ``bright`` would turn into its brown, so then it is a lighter
    ``deep``.
    """

    def differs(color: str) -> bool:
        turned = abs(_hue(color)[0] - _hue(bright)[0])
        is_loud = _loud(color) >= _loud(bright) * _LOUD_ENOUGH
        return is_loud and min(turned, 1 - turned) >= _SAME_HUE

    return _least_alike(filter(differs, colors), deep, bright) or _lifted(deep)


def _parted(color: str, deep: str, bright: str) -> float:
    return min(_apart(color, deep), _apart(color, bright))


def brand_from(colors: Iterable[str]) -> Brand:
    """The brand of a company with these ``colors``, of which there is at least one."""
    known = sorted({each.lower() for each in colors})
    deep, paper = (pick(known, key=relative_luminance) for pick in (min, max))
    loud = _loudest(known, 0) or deep
    bright = _loudest(known, _BRIGHT) or mixed(loud, WHITE, _TINT)
    strong = _strong(known, deep, bright)
    lit = [each for each in known if relative_luminance(each) >= _MIDDLE]
    second = _least_alike(known, deep, bright) or bright
    accent = min(lit, key=lambda each: (_apart(each, second), each), default=second)
    soft = [each for each in known if each not in {bright, accent}]
    pale = _loudest(soft, _PALE) or mixed(deep, WHITE, _PALE_TINT)
    own = bright if bright in known else accent
    return Brand(deep, bright, strong, accent, pale, paper, own)


def brand_of(project: CarouselProject) -> Brand | None:
    """The brand stored with ``project``; None for a profile without own colours."""
    visual = carousel_profile(project).visual
    if not visual.palette:
        return None
    brand = brand_from([*visual.palette.values(), *visual.shades.values()])
    given = visual.palette.get(ETIQUETA_ACCENT)
    own = brand.own if given is None else given.lower()
    return replace(brand, own=own, is_first_edition=visual.edition is None)


def moved(color: str, towards: str, enough: Rule) -> str:
    """The first step from ``color`` to ``towards`` that is ``enough``."""
    steps = (mixed(color, towards, step / _STEPS) for step in range(_STEPS + 1))
    return next((step for step in steps if enough(step)), towards)


def darker(color: str, most: float) -> str:
    """``color``, at most as light as ``most``."""
    return moved(color, BLACK, lambda each: relative_luminance(each) <= most)


def are_alike(first: str, second: str, within: float = _SAME) -> bool:
    """Whether two colours look like one, or are ``within`` a distance up to 442."""
    return _apart(first, second) < within


def most_like(color: str, others: Iterable[str]) -> str | None:
    """The one of ``others`` that looks most like ``color``; None without any."""
    return min(others, key=lambda each: _apart(color, each), default=None)


def lighter(color: str, least: float) -> str:
    """``color``, at least as light as ``least``."""
    return moved(color, WHITE, lambda each: relative_luminance(each) >= least)


def away_from(others: Mapping[str, float]) -> Rule:
    """Whether a colour has the contrast ``others`` ask for."""
    return lambda color: all(
        contrast_of(color, other) >= least for other, least in others.items()
    )


def brand_css(colors: Mapping[str, str]) -> str:
    """The rule that gives every slide these variables, after those of the family."""
    rules = ";".join(f"{name}:{value}" for name, value in colors.items())
    return f"\n.ig-slide-inner{{{rules}}}"


__all__ = [
    "BLACK",
    "WHITE",
    "Brand",
    "Rule",
    "Tones",
    "are_alike",
    "away_from",
    "brand_css",
    "brand_from",
    "brand_of",
    "darker",
    "lighter",
    "most_like",
    "moved",
]
