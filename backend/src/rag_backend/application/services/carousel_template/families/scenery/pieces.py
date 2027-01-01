"""The closed set of drawings, and how one of them is put on a slide.

Each piece is a small svg file beside this module, drawn with five colours by class
(``scenery.css``) and standing on the lower edge of its own box. A family gives the
variables ``--night``, ``--deep``, ``--sun``, ``--pale`` and ``--paper``. Windows carry
the class ``glass`` and light up in the order they are drawn in. The value of a piece is
the place of its file, so that a cat in the street is not the cat in a window.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path

from rag_backend.domain.constants import ENCODING_UTF8

_HERE = Path(__file__).parent
SCENERY_CSS = (_HERE / "scenery.css").read_text(encoding=ENCODING_UTF8)
_FILE = re.compile(r'<svg [^>]*viewBox="0 0 (\d+) (\d+)"[^>]*>(.*)</svg>', re.DOTALL)
_GLASS = 'class="glass'
_LIT = 'class="lit glass'


class Building(StrEnum):
    """A house or another building with windows, 400 to 1000 wide."""

    TWO_STOREY = "buildings/two_storey"
    VERANDA = "buildings/veranda"
    GARAGE = "buildings/garage"
    NARROW = "buildings/narrow"
    STILTS = "buildings/stilts"
    DOORSTEP = "buildings/doorstep"
    COTTAGE = "buildings/cottage"
    BARN = "buildings/barn"
    SHOP = "buildings/shop"
    BAKERY = "buildings/bakery"
    WORKSHOP = "buildings/workshop"
    SCHOOL = "buildings/school"
    CLINIC = "buildings/clinic"
    OFFICE = "buildings/office"
    FACTORY = "buildings/factory"
    STATION = "buildings/station"
    ANTENNA = "buildings/antenna"
    OBSERVATORY = "buildings/observatory"
    COURT = "buildings/court"
    KIOSK = "buildings/kiosk"


class Street(StrEnum):
    """What stands in front of the buildings."""

    TREE = "street/tree"
    PINE = "street/pine"
    PALM = "street/palm"
    BICYCLE = "street/bicycle"
    CAT = "street/cat"
    DOG = "street/dog"
    LAUNDRY = "street/laundry"
    BOAT = "street/boat"
    LAMP = "street/lamp"
    BENCH = "street/bench"
    TANK = "street/tank"
    CAR = "street/car"
    POTS = "street/pots"


class Sill(StrEnum):
    """What is seen in a window, 190 x 195: dark while it is unlit."""

    PERSON = "sills/person"
    PLANT = "sills/plant"
    CAT = "sills/cat"
    CUP = "sills/cup"
    BOOKS = "sills/books"
    LAMP = "sills/lamp"
    SCREEN = "sills/screen"
    CLOCK = "sills/clock"
    JARS = "sills/jars"
    LETTER = "sills/letter"
    COINS = "sills/coins"
    PAN = "sills/pan"


class Far(StrEnum):
    """Small houses and trees for a ridge far away."""

    HOUSE = "far/one"
    TALL_HOUSE = "far/two"
    LONG_HOUSE = "far/three"
    TOWER = "far/four"
    TREES = "far/five"


Piece = Building | Street | Sill | Far


@dataclass(frozen=True)
class Drawn:
    """A piece as its file has it."""

    width: int
    height: int
    inner: str

    @property
    def windows(self) -> int:
        """How many windows can be lit."""
        return self.inner.count(_GLASS)

    def lit(self, share: float) -> str:
        """The drawing with ``share`` of its windows lit, the first ones first."""
        return self.inner.replace(_GLASS, _LIT, round(self.windows * share))


@cache
def drawn(piece: Piece) -> Drawn:
    """The drawing of ``piece``."""
    file = _HERE / f"{piece.value}.svg"
    found = _FILE.search(file.read_text(encoding=ENCODING_UTF8))
    if found is None:
        raise ValueError(file.name)
    return Drawn(int(found[1]), int(found[2]), found[3].strip())


@dataclass(frozen=True)
class Stand:
    """Where a piece stands: its left edge and its foot, its scale and its lights.

    ``wall`` is the CSS variable of its walls. ``flipped`` shows it mirrored.
    """

    left: float
    foot: float
    scale: float = 1
    lights: float = 0
    wall: str = "--paper"
    flipped: bool = False


def placed(piece: Piece, stand: Stand) -> str:
    """The svg of ``piece`` where it stands."""
    found = drawn(piece)
    left = stand.left + (found.width * stand.scale if stand.flipped else 0)
    across = -stand.scale if stand.flipped else stand.scale
    top = stand.foot - found.height * stand.scale
    on = " on" if isinstance(piece, Sill) and stand.lights else ""
    return (
        f'<g class="sc{on}" data-piece="{piece.value}" '
        f'style="--wall:var({stand.wall})" '
        f'transform="translate({left:.0f} {top:.0f}) '
        f'scale({across:.3f} {stand.scale:.3f})">{found.lit(stand.lights)}</g>'
    )


__all__ = [
    "SCENERY_CSS",
    "Building",
    "Drawn",
    "Far",
    "Piece",
    "Sill",
    "Stand",
    "Street",
    "drawn",
    "placed",
]
