"""What the shops of the street work with: large drawings, one small svg file each.

They use the colours of the family by class (``wares.css``) and stand on the lower edge
of their own box.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path

from rag_backend.domain.constants import ENCODING_UTF8

_HERE = Path(__file__).parent
WARES_CSS = (_HERE / "wares.css").read_text(encoding=ENCODING_UTF8)
_FILE = re.compile(r'<svg [^>]*viewBox="0 0 (\d+) (\d+)"[^>]*>(.*)</svg>', re.DOTALL)


class Ware(StrEnum):
    """One thing, 360 to 560 wide; the value is the name of its file."""

    BICYCLE = "bicycle"
    TAILOR = "tailor"
    ARMCHAIR = "armchair"
    POT = "pot"
    DESK_LAMP = "desk_lamp"
    RADIO = "radio"
    COMPUTER = "computer"
    BOOKS = "books"
    BALANCE = "balance"
    TYPEWRITER = "typewriter"
    GARDEN = "garden"
    SUITCASES = "suitcases"
    PHARMACY = "pharmacy"
    BREAD = "bread"
    TOOLBOX = "toolbox"
    GLOBE = "globe"
    COFFEE = "coffee"
    LADDER = "ladder"
    PAPERS = "papers"
    REGISTER = "register"
    SOFA = "sofa"


@dataclass(frozen=True)
class Drawn:
    """A thing as its file has it."""

    width: int
    height: int
    inner: str


@cache
def drawn(ware: Ware) -> Drawn:
    """The drawing of ``ware``."""
    text = (_HERE / "wares" / f"{ware.value}.svg").read_text(encoding=ENCODING_UTF8)
    found = _FILE.search(text)
    if found is None:
        raise ValueError(ware.value)
    return Drawn(int(found[1]), int(found[2]), found[3].strip())


@dataclass(frozen=True)
class Spot:
    """Where a thing may stand: its middle, its foot and the room it has."""

    middle: float
    foot: float
    width: float
    height: float

    def scale(self, ware: Ware) -> float:
        """The largest scale at which ``ware`` stays inside."""
        found = drawn(ware)
        return min(self.width / found.width, self.height / found.height)

    def size(self, ware: Ware) -> tuple[float, float]:
        """How wide and how tall ``ware`` is here."""
        found, scale = drawn(ware), self.scale(ware)
        return found.width * scale, found.height * scale


def stand(ware: Ware, spot: Spot) -> str:
    """The svg of ``ware`` as large as its spot allows."""
    wide, tall = spot.size(ware)
    return (
        f'<g class="ware" data-ware="{ware.value}" '
        f'transform="translate({spot.middle - wide / 2:.0f} {spot.foot - tall:.0f}) '
        f'scale({spot.scale(ware):.3f})">{drawn(ware).inner}</g>'
    )


__all__ = ["WARES_CSS", "Drawn", "Spot", "Ware", "drawn", "stand"]
