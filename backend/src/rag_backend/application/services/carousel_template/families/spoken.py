"""A text as a reader takes it in: without its marks, and the words that stand out."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.helpers import (
    _BOLD_RE,
    _normalize_inline_markup,
    _plain_text_for_attribute,
)
from rag_backend.application.services.carousel_template.text_marks import (
    without_marks,
)


def plain_text(text: str) -> str:
    """``text`` as it is read, with nothing of how it is drawn."""
    return _plain_text_for_attribute(text)


def bold_parts(text: str) -> tuple[str, ...]:
    """The words of ``text`` its author set in bold, in order."""
    found = _BOLD_RE.findall(_normalize_inline_markup(without_marks(text)))
    return tuple(plain for each in found if (plain := plain_text(each)))


__all__ = ["bold_parts", "plain_text"]
