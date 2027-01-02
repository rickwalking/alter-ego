"""What an agent of the team says to a person, as it is stored."""

from __future__ import annotations

import re

SAID_MAX_CHARS = 4_000
"""A safety limit, far beyond the few sentences the prompts ask for."""

_ELLIPSIS = "\u2026"
_BROKEN_WORD = re.compile(r"\S+\Z")
_LOOSE_END = " \n\t,;:"


def whole_words(said: str, longest: int = SAID_MAX_CHARS) -> str:
    """``said``; beyond the limit it ends after a whole word, with an ellipsis."""
    if len(said) <= longest:
        return said
    kept = said[: longest - len(_ELLIPSIS)]
    if not said[len(kept)].isspace():
        kept = _BROKEN_WORD.sub("", kept) or kept
    return kept.rstrip(_LOOSE_END) + _ELLIPSIS


__all__ = ["SAID_MAX_CHARS", "whole_words"]
