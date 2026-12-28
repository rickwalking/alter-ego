"""The closing line of the last slide, when a person wrote another one.

Without it the slide says the sentence its studio closes every carousel with, so a
slide only keeps a line that differs from that sentence.
"""

from __future__ import annotations

CLOSING_LINE_KEY = "closing_line"


def own_closing_line(raw: object) -> str | None:
    """The line a person wrote, or None for the studio's sentence."""
    return raw.strip() or None if isinstance(raw, str) else None


__all__ = ["CLOSING_LINE_KEY", "own_closing_line"]
