"""Type sizes that fit, from the real widths of the template's own fonts."""

from __future__ import annotations

import base64
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

_FONTS_DIR = Path(__file__).parent / "fonts"
_MEASURE_SIZE = 200
_FIT = 0.96


@dataclass(frozen=True)
class Face:
    """A font file and, for a variable font, the weight to measure."""

    filename: str
    weight: int | None = None


HEADING_FACE = Face("Gabarito.ttf", 800)
BODY_FACE = Face("Gabarito.ttf", 600)
HAND_FACE = Face("GochiHand.ttf")


@dataclass(frozen=True)
class TextStyle:
    """How a block is set: its face, line height and sizes, largest first."""

    face: Face
    line_height: float
    sizes: tuple[int, ...]


@dataclass(frozen=True)
class FittedText:
    """The template's size, the height the wrapped text takes and the size shown.

    ``shown`` differs only for a text a person made larger or smaller. What is sized
    after another text follows ``size``, so changing one text leaves the others alone.
    """

    size: int
    height: float
    asked: int | None = None

    @property
    def shown(self) -> int:
        """The size the text is drawn at."""
        return self.size if self.asked is None else self.asked


@dataclass(frozen=True)
class Box:
    """The space a block may take."""

    width: float
    height: float


def font_file(filename: str) -> Path:
    """Where the template's font of that name is shipped."""
    return _FONTS_DIR / filename


def font_data_uri(filename: str) -> str:
    """The unmodified font file as a data URI, so a slide never depends on a network."""
    encoded = base64.b64encode(font_file(filename).read_bytes()).decode("ascii")
    return f"data:font/ttf;base64,{encoded}"


@lru_cache(maxsize=8)
def _font(face: Face) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(_FONTS_DIR / face.filename), _MEASURE_SIZE)
    if face.weight is not None:
        font.set_variation_by_axes([face.weight])
    return font


def text_width(text: str, face: Face, size: float) -> float:
    """The width of ``text`` on one line."""
    return float(_font(face).getlength(text)) * size / _MEASURE_SIZE


def line_count(text: str, face: Face, box: tuple[float, float]) -> int:
    """The lines ``text`` wraps to in ``box``, a (size, width) pair."""
    size, width = box
    lines, current = 1, ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and text_width(candidate, face, size) > width:
            lines, current = lines + 1, word
        else:
            current = candidate
    return lines


def widest_word(text: str, face: Face, size: float) -> float:
    """The width of the word that needs the most room; words are never broken."""
    return max((text_width(word, face, size) for word in text.split()), default=0)


def fit_text(text: str, style: TextStyle, box: Box) -> FittedText:
    """The largest size of ``style`` whose text fits ``box``, else the smallest."""
    fitted = FittedText(style.sizes[0], 0)
    if not text.strip():
        return fitted
    for size in style.sizes:
        lines = line_count(text, style.face, (size, box.width))
        fitted = FittedText(size, lines * size * style.line_height)
        word_fits = widest_word(text, style.face, size) <= box.width
        if word_fits and fitted.height <= box.height:
            return fitted
    return fitted


@dataclass(frozen=True)
class SizeRequest:
    """How many times larger a person wants a text, and where it has to fit."""

    style: TextStyle
    box: Box
    factor: float


def stepped(text: str, fitted: FittedText, request: SizeRequest) -> FittedText:
    """``fitted`` at the size asked for, never larger than what still fits."""
    if request.factor == 1:
        return fitted
    face, spacing, box = request.style.face, request.style.line_height, request.box
    size = round(fitted.size * request.factor)
    while size > fitted.size:
        height = line_count(text, face, (size, box.width)) * size * spacing
        if height <= box.height and widest_word(text, face, size) <= box.width:
            break
        size -= 1
    lines = line_count(text, face, (size, box.width))
    return FittedText(fitted.size, lines * size * spacing, size)


def fit_line(text: str, box: Box) -> float:
    """The handwriting size at which ``text`` fits ``box`` on one line.

    A browser rounds glyph widths its own way, so a little of the width stays free.
    """
    width = text_width(text, HAND_FACE, 1)
    return min(box.height, box.width * _FIT / width) if width else box.height


def fit_lines(texts: Sequence[str], box: Box) -> float:
    """One handwriting size at which every line fits ``box``."""
    return min((fit_line(text, box) for text in texts), default=box.height)


__all__ = [
    "BODY_FACE",
    "HAND_FACE",
    "HEADING_FACE",
    "Box",
    "Face",
    "FittedText",
    "SizeRequest",
    "TextStyle",
    "fit_line",
    "fit_lines",
    "fit_text",
    "font_data_uri",
    "font_file",
    "line_count",
    "stepped",
    "text_width",
    "widest_word",
]
