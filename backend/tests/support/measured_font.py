"""A font file whose letters are as wide as measured, and nothing more.

The families load their fonts from Google Fonts, which a test must not need. Where a
text breaks depends only on how wide each letter is, so a box of that width stands in for
the letter. Its lines are as high as the real font's, which decides what seems to stand
out of a slide.
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.type_fit import (
    WIDTHS_DIR,
)

_UNITS = 1000
_BOX = 500


@dataclass(frozen=True)
class Measured:
    """The widths of a font, and how high its lines are over and under their foot."""

    widths: str
    ascent: int
    descent: int


def _box(width: int) -> bytes:
    """A closed rectangle, a little narrower than the letter it stands for."""
    left, right = 20, max(width - 20, 40)
    head = struct.pack(">hhhhh", 1, left, 0, right, _BOX)
    points = struct.pack(">HH4B", 3, 0, 1, 1, 1, 1)
    across = struct.pack(">4h", left, 0, right - left, 0)
    down = struct.pack(">4h", 0, _BOX, 0, -_BOX)
    glyph = head + points + across + down
    return glyph + b"\0" * (-len(glyph) % 4)


def _cmap(codes: list[int]) -> bytes:
    """Each code to its glyph, one segment for each, as format 4 has it."""
    ends = [*codes, 0xFFFF]
    deltas = [(at + 1 - code) % 0x10000 for at, code in enumerate(codes)] + [1]
    count = len(ends)
    power = 1 << (count.bit_length() - 1)
    search = struct.pack(
        ">HHHH", count * 2, power * 2, power.bit_length() - 1, (count - power) * 2
    )
    row = f">{count}H"
    body = (
        search
        + struct.pack(row, *ends)
        + b"\0\0"
        + struct.pack(row, *ends)
        + struct.pack(row, *deltas)
        + struct.pack(row, *([0] * count))
    )
    table = struct.pack(">HHH", 4, len(body) + 6, 0) + body
    return struct.pack(">HHHHI", 0, 1, 3, 1, 12) + table


def _name() -> bytes:
    text = "Measured".encode("utf-16-be")
    records = b"".join(
        struct.pack(">6H", 3, 1, 0x409, kind, len(text), 0) for kind in (1, 2, 4, 6)
    )
    return struct.pack(">HHH", 0, 4, 6 + len(records)) + records + text


def _os2(codes: list[int], font: Measured) -> bytes:
    start = struct.pack(">hHHHH", 500, 400, 5, 0, 0) + struct.pack(">10h", *[0] * 10)
    middle = struct.pack(">h10s4I4s", 0, b"\0" * 10, 0, 0, 0, 0, b"TEST")
    first, last = min(codes), min(max(codes), 0xFFFF)
    end = struct.pack(">HHH", 0x40, first, last)
    lines = struct.pack(
        ">hhhHH", font.ascent, -font.descent, 0, font.ascent, font.descent
    )
    return struct.pack(">H", 0) + start + middle + end + lines


def _tables(widths: dict[str, int], font: Measured) -> dict[bytes, bytes]:
    codes = sorted(ord(letter) for letter in widths)
    advances = [_UNITS, *(widths[chr(code)] for code in codes)]
    spaces = {ord(" "), 0xA0}
    glyphs = [_box(_UNITS)] + [
        b"" if code in spaces else _box(widths[chr(code)]) for code in codes
    ]
    offsets = [0]
    for glyph in glyphs:
        offsets.append(offsets[-1] + len(glyph))
    count = len(glyphs)
    return {
        b"OS/2": _os2(codes, font),
        b"cmap": _cmap(codes),
        b"glyf": b"".join(glyphs),
        b"head": struct.pack(
            ">IIIIHHQQhhhhHHhhh",
            *(0x10000, 0x10000, 0, 0x5F0F3CF5, 0, _UNITS, 0, 0),
            *(0, 0, max(advances), font.ascent, 0, 8, 2, 1, 0),
        ),
        b"hhea": struct.pack(
            ">IhhhH11hH",
            *(0x10000, font.ascent, -font.descent, 0, max(advances)),
            *(0, 0, max(advances), 1, 0, 0, 0, 0, 0, 0, 0, count),
        ),
        b"hmtx": b"".join(struct.pack(">Hh", each, 20) for each in advances),
        b"loca": struct.pack(f">{count + 1}I", *offsets),
        b"maxp": struct.pack(">IH13H", 0x10000, count, 4, 1, 0, 0, 1, *[0] * 8),
        b"name": _name(),
        b"post": struct.pack(">IIhhIIIII", 0x30000, 0, 0, 0, 0, 0, 0, 0, 0),
    }


def _sum(data: bytes) -> int:
    padded = data + b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(padded) // 4}I", padded)) & 0xFFFFFFFF


def measured_font(font: Measured) -> bytes:
    """The font for the widths written down in ``font``."""
    widths = json.loads((WIDTHS_DIR / font.widths).read_text(encoding="utf-8"))
    tables = _tables(widths, font)
    count = len(tables)
    power = 1 << (count.bit_length() - 1)
    head = struct.pack(
        ">IHHHH",
        *(0x10000, count, power * 16, power.bit_length() - 1, (count - power) * 16),
    )
    directory, body = b"", b""
    start = len(head) + 16 * count
    for tag, data in sorted(tables.items()):
        place = start + len(body)
        directory += tag + struct.pack(">III", _sum(data), place, len(data))
        body += data + b"\0" * (-len(data) % 4)
    return head + directory + body


__all__ = ["Measured", "measured_font"]
