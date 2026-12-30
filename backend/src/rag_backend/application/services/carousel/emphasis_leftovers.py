"""Emphasis left around what a repair took out.

Taking a phrase out of a text can leave its marks behind, around a comma and a last word
("** , gente**"). Such marks emphasise nothing: they never belong on a slide.

Pure: no DB, no LLM.
"""

from __future__ import annotations

import re

_LEFTOVER_WORDS = 3
_PAIR = re.compile(
    r"\*\*(?P<md>.+?)\*\*|<strong>(?P<html>.*?)</strong>", re.DOTALL | re.IGNORECASE
)
_OPENS_CUT = re.compile(r"\s*[,;:!?)\]]")


def _words(match: re.Match[str]) -> str:
    return match["md"] or match["html"] or ""


def _is_leftover(match: re.Match[str]) -> bool:
    inside = _words(match)
    return bool(_OPENS_CUT.match(inside)) or not re.search(r"\w", inside)


def has_leftover_emphasis(text: str) -> bool:
    """Whether an emphasis holds no word, or starts in the middle of a phrase."""
    return any(_is_leftover(match) for match in _PAIR.finditer(text))


def _cleaned(match: re.Match[str]) -> str:
    """What stays of an emphasis: all of it, its words, or nothing.

    A few words that open a line after a comma are the end of a phrase that is gone.
    """
    if not _is_leftover(match):
        return match.group(0)
    inside = _words(match)
    line = match.string[: match.start()].rpartition("\n")[2]
    if not line.strip() and len(inside.split()) <= _LEFTOVER_WORDS:
        return ""
    return inside


def drop_leftover_emphasis(text: str) -> str:
    """``text`` without marks around leftovers; every other emphasis stays."""
    cleaned = _PAIR.sub(_cleaned, text)
    return cleaned if cleaned == text else cleaned.strip()


__all__ = ["drop_leftover_emphasis", "has_leftover_emphasis"]
