"""The marks around somebody else's words: nobody takes them for the author's."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.kit import plain_text

_BEFORE, _AFTER = "\u201c", "\u201d"
"""Both languages of the studio, of Brazil and of the United States, use these."""

_OPENING, _CLOSING = '\u201c\u201e\u00ab"', '\u201d\u00bb"'
_ENDS = ".,;:!?\u2026 "


def _closes_early(inner: str) -> bool:
    """Whether the first mark within the words ends what the first one opened."""
    marks = _OPENING + _CLOSING
    first = next((at for at, each in enumerate(inner) if each in marks), None)
    return first is not None and first > 0 and not inner[first - 1].isspace()


def quoted(words: str) -> str:
    """``words`` between quotation marks; those they have already are not doubled."""
    said = plain_text(words).strip().rstrip(_ENDS)
    if not said:
        return words
    opens, closes = said[0] in _OPENING, said[-1] in _CLOSING
    inner = said[int(opens) : len(said) - int(closes)]
    if opens and closes and not _closes_early(inner):
        return words
    is_half = opens != closes and not set(inner) & set(_OPENING + _CLOSING)
    before = "" if is_half and opens else _BEFORE
    after = "" if is_half and closes else _AFTER
    return f"{before}{words}{after}"


__all__ = ["quoted"]
