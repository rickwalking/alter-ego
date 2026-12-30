"""A cover drawn by code: shapes and colours, no person, no text, no company.

The same topic always gets the same cover. The shapes stay in the middle, where neither
the title of a news slide (below) nor that of an opinion (above) lies.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from io import BytesIO
from itertools import chain, pairwise, product
from typing import TypeVar

from PIL import Image, ImageDraw, ImageFilter

from rag_backend.domain.constants.slide_cover import (
    COVER_AI_MIN_HEIGHT,
    COVER_AI_MIN_WIDTH,
)

_SCALE = 2
_WIDTH, _HEIGHT = COVER_AI_MIN_WIDTH * _SCALE, COVER_AI_MIN_HEIGHT * _SCALE
_CENTRE = (_WIDTH * 0.5, _HEIGHT * 0.42)
_QUALITY = 92
_FEW, _HALF = 0.14, 0.5
_RACK_WIDTH, _ROW = 250, 62
_BYTES, _STEPS = 6, 2.0**48
_Colour = tuple[int, int, int]
_Point = tuple[float, float]


@dataclass(frozen=True)
class _Palette:
    top: _Colour
    bottom: _Colour
    accent: _Colour
    second: _Colour


_PALETTES = (
    _Palette((9, 18, 38), (4, 8, 18), (64, 196, 255), (52, 92, 190)),
    _Palette((24, 12, 40), (9, 5, 18), (190, 132, 255), (110, 62, 190)),
    _Palette((5, 30, 30), (3, 12, 14), (72, 226, 178), (26, 120, 116)),
    _Palette((38, 20, 10), (14, 8, 6), (255, 170, 84), (178, 84, 40)),
)


_Choice = TypeVar("_Choice")


class _Chance:
    """Numbers that look like chance and are always the same for one ``seed``."""

    def __init__(self, seed: str) -> None:
        self._seed, self._turn = seed, 0

    def random(self) -> float:
        """A number from 0 up to 1."""
        self._turn += 1
        said = hashlib.sha256(f"{self._seed}:{self._turn}".encode()).digest()
        return int.from_bytes(said[:_BYTES]) / _STEPS

    def randrange(self, start: int, stop: int) -> int:
        """A whole number from ``start`` up to ``stop``."""
        return start + int(self.random() * (stop - start))

    def choice(self, options: Sequence[_Choice]) -> _Choice:
        """One of ``options``."""
        return options[self.randrange(0, len(options))]


@dataclass(frozen=True)
class _Sheet:
    draw: ImageDraw.ImageDraw
    colours: _Palette
    chance: _Chance


def _mixed(one: _Colour, other: _Colour, part: float) -> _Colour:
    red, green, blue = (
        round(a + (b - a) * part) for a, b in zip(one, other, strict=True)
    )
    return red, green, blue


def _dot(sheet: _Sheet, spot: tuple[float, float, float], colour: _Colour) -> None:
    x, y, radius = spot
    sheet.draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=colour)


def _rings(sheet: _Sheet) -> None:
    """Open rings around one point, with a dot running on each."""
    x, y = _CENTRE
    for ring in range(9):
        radius = 130 + ring * 98
        start = sheet.chance.randrange(0, 360)
        length = sheet.chance.randrange(150, 320)
        colour = _mixed(sheet.colours.accent, sheet.colours.second, ring / 8)
        box = (x - radius, y - radius, x + radius, y + radius)
        sheet.draw.arc(box, start, start + length, fill=colour, width=14 - ring)
        angle = math.radians(start + length)
        across, down = radius * math.cos(angle), radius * math.sin(angle)
        _dot(sheet, (x + across, y + down, 22 - ring), colour)
    _dot(sheet, (x, y, 62), sheet.colours.accent)


def _joined(layers: list[list[_Point]]) -> Iterator[tuple[_Point, _Point]]:
    """Every point of a layer with every point of the next one."""
    for left, right in pairwise(layers):
        yield from product(left, right)


def _net(sheet: _Sheet) -> None:
    """Points in layers, each joined with the next layer."""
    x, y = _CENTRE
    faint = _mixed(sheet.colours.bottom, sheet.colours.second, 0.6)
    layers = [
        [(x + at * 400, y + (n - (size - 1) / 2) * 196) for n in range(size)]
        for at, size in enumerate((4, 6, 7, 6, 4), start=-2)
    ]
    for one, other in _joined(layers):
        lit = sheet.chance.random() < _FEW
        colour = sheet.colours.accent if lit else faint
        sheet.draw.line((one, other), fill=colour, width=6 if lit else 3)
    for across, down in chain.from_iterable(layers):
        lit = sheet.chance.random() < _HALF
        _dot(sheet, (across, down, 34), sheet.colours.bottom)
        colour = sheet.colours.accent if lit else sheet.colours.second
        _dot(sheet, (across, down, 26), colour)


def _racks(sheet: _Sheet) -> None:
    """Racks beside each other with small lights, as in a data center."""
    x, _ = _CENTRE
    step = _RACK_WIDTH + 44
    for rack in range(-3, 3):
        near = 1 - abs(rack + 0.5) / 4.2
        _rack(sheet, x + rack * step + 22, near)


def _rack(sheet: _Sheet, left: float, near: float) -> None:
    """One rack; those in the middle are taller and brighter."""
    colours, right = sheet.colours, left + _RACK_WIDTH
    rows = round(13 + 5 * near)
    top = _CENTRE[1] - (rows * _ROW + 40) / 2
    body = _mixed(colours.bottom, colours.second, 0.22 + 0.24 * near)
    box = (left, top, right, top + rows * _ROW + 40)
    sheet.draw.rounded_rectangle(box, 22, fill=body)
    shelf = _mixed(body, colours.second, 0.55)
    for row in range(rows):
        high = top + 34 + row * _ROW
        inside = (left + 26, high, right - 26, high + 34)
        sheet.draw.rounded_rectangle(inside, 9, fill=shelf)
        for light in range(3):
            lit = sheet.chance.random() < _HALF * near
            spot = (right - 52 - light * 34, high + 17, 8)
            _dot(sheet, spot, colours.accent if lit else body)


_MOTIFS: tuple[Callable[[_Sheet], None], ...] = (_rings, _net, _racks)


def _ground(colours: _Palette) -> Image.Image:
    column = Image.new("RGB", (1, _HEIGHT))
    for row in range(_HEIGHT):
        column.putpixel((0, row), _mixed(colours.top, colours.bottom, row / _HEIGHT))
    return column.resize((_WIDTH, _HEIGHT))


def designed_cover(topic_id: str) -> bytes:
    """The WebP file of the cover of one topic."""
    chance = _Chance(topic_id)
    colours = chance.choice(_PALETTES)
    drawn = Image.new("RGB", (_WIDTH, _HEIGHT))
    chance.choice(_MOTIFS)(_Sheet(ImageDraw.Draw(drawn), colours, chance))
    mask = drawn.convert("L").point(lambda light: 255 if light else 0)
    ground = _ground(colours)
    glow = drawn.filter(ImageFilter.GaussianBlur(90))
    lit = Image.blend(
        ground, Image.composite(glow, ground, Image.new("L", glow.size, 150)), 0.55
    )
    lit.paste(drawn, mask=mask)
    size = (COVER_AI_MIN_WIDTH, COVER_AI_MIN_HEIGHT)
    written = BytesIO()
    lit.resize(size, Image.Resampling.LANCZOS).save(written, "WEBP", quality=_QUALITY)
    return written.getvalue()


__all__ = ["designed_cover"]
