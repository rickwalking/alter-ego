"""The size of a cover's title, so that it stays above the person in the photo.

A person stands in the lower part of a cover, so the text has a room at the top. A long
title gets smaller letters until its lines fit there.
"""

from __future__ import annotations

HOOK_TEXT_ROOM = 200
"""Height for the title, in pixels of the 1080x1350 file."""

_SIZES = (92, 84, 76, 68, 60, 52)
_LINE_WIDTH = 920
_LETTER_WIDTH = 0.57


def _lines(text: str, size: int) -> int:
    """How many lines ``text`` takes in letters of ``size``."""
    room = _LINE_WIDTH / (size * _LETTER_WIDTH)
    lines, used = 1, 0
    for word in text.split():
        wanted = used + len(word) + (1 if used else 0)
        if used and wanted > room:
            lines, used = lines + 1, len(word)
        else:
            used = wanted
    return lines


def hook_title_size(text: str) -> int:
    """The largest letters that keep ``text`` in its room."""
    for size in _SIZES:
        if _lines(text, size) * size <= HOOK_TEXT_ROOM:
            return size
    return _SIZES[-1]


__all__ = ["HOOK_TEXT_ROOM", "hook_title_size"]
