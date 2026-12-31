"""The front of a house as large as the slide: its eaves, its wall and its windows."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Sill,
    Stand,
    placed,
)

UNDER_EAVES = 206
"""Where the texts on a wall begin."""

FRAME, _DEEP = 230, 20
"""The outer side of a window, and how thick its frame is."""

SHUTTER = 36
"""What an open shutter takes at each side of a window."""

_LEAST_SIDE = 120

_EAVES = (
    "M0 0H1080V126L1000 148L870 130L720 162L560 136L410 168L240 132L0 170Z",
    "M0 150L240 114L410 148L560 118L720 144L870 112L1000 130L1080 108V154"
    "L1000 174L870 154L720 186L560 160L410 192L240 156L0 194Z",
)


def wall(color: str) -> str:
    """The wall from edge to edge, in the class ``color``, under the eaves."""
    night, deep = _EAVES
    return (
        f'<path class="{color}" d="M0 0H{SLIDE_WIDTH}V{SLIDE_HEIGHT}H0Z"/>'
        f'<path class="night" d="{night}"/><path class="deep" d="{deep}"/>'
    )


def _shutters() -> str:
    """Both shutters of a window, wide open."""
    inner, outer = _DEEP, FRAME - _DEEP
    return (
        f'<path class="s o" d="M{inner} {inner}L-{SHUTTER} 44V196L{inner} {outer}Z'
        f'M{outer} {inner}L{FRAME + SHUTTER} 44V196L{outer} {outer}Z"/>'
        '<path class="ld" stroke-width="7" d="M-18 64L10 52M-18 104L10 92'
        'M-18 144L10 132M220 52L248 64M220 92L248 104M220 132L248 144"/>'
    )


@dataclass(frozen=True)
class Window:
    """A window ``side`` wide at ``left`` and ``top``, with something on its sill."""

    left: float
    top: float
    side: float
    sill: Sill
    is_lit: bool

    def drawn(self) -> str:
        """The window: dark behind its glass, or lit with its shutters open."""
        ground, line = ("s", "ld") if self.is_lit else ("d", "lp")
        cross = "ld" if self.is_lit else "ln"
        inside = placed(self.sill, Stand(_DEEP, 212, 1, float(self.is_lit)))
        scale = self.side / FRAME
        return (
            f'<g transform="translate({self.left:.0f} {self.top:.0f}) '
            f'scale({scale:.3f})"><g class="sc">'
            f'<path class="{ground} o" d="M0 0H{FRAME}V{FRAME + 2}H0Z"/>'
            f'<path class="{line}" stroke-width="8" d="M20 20H210V212H20Z"/>'
            f'<path class="{cross}" stroke-width="10" d="M115 22V210M22 116H208"/></g>'
            f'{inside}<g class="sc">'
            f"{_shutters() if self.is_lit else ''}</g></g>"
        )


def low_windows(top: float, bottom: float, lights: float) -> str:
    """A row of windows in what a long text leaves free, where that is enough."""
    side = min(210.0, bottom - top)
    if side < _LEAST_SIDE:
        return ""
    sills = (Sill.PLANT, Sill.CAT, Sill.LAMP)
    gap = (SLIDE_WIDTH - 3 * side) / 3
    return "".join(
        Window(
            gap / 2 + at * (side + gap),
            bottom - side,
            side,
            sill,
            at < lights * 3 - 0.5,
        ).drawn()
        for at, sill in enumerate(sills)
    )


__all__ = ["FRAME", "SHUTTER", "UNDER_EAVES", "Window", "low_windows", "wall"]
