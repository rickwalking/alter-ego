"""What a person asks of the pictures, read for each slide."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

MAX_PICTURE_WISH_CHARS = 600


@dataclass(frozen=True, kw_only=True)
class PictureWishToRead:
    """A wish and the carousel it is about.

    ``slides`` maps each number to what the slide says, ``known`` to what was asked of
    its picture before. ``chosen`` are the slides the person ticked, empty when they
    ticked none. ``scenes`` say what each picture shows. ``direction`` are the
    sentences every picture is drawn with.
    """

    wish: str
    slides: Mapping[int, str]
    known: Mapping[int, str] = field(default_factory=dict)
    chosen: frozenset[int] = frozenset()
    scenes: Mapping[int, str] = field(default_factory=dict)
    direction: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class PictureWish:
    """The pictures to draw again, each with everything asked of it.

    ``said`` answers what cannot be done, or asks back. ``misplaced`` maps a sentence of
    the direction (0-based) to the slides it is really about.
    """

    pictures: Mapping[int, str] = field(default_factory=dict)
    said: str = ""
    misplaced: Mapping[int, frozenset[int]] = field(default_factory=dict)


__all__ = ["MAX_PICTURE_WISH_CHARS", "PictureWish", "PictureWishToRead"]
