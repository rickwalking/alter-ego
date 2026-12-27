"""LinkedIn's "little" text format.

Every reserved character is escaped, also where it means nothing. Hashtags stay
hashtags.
"""

from __future__ import annotations

import re

_RESERVED = re.compile(r"([\\|{}@\[\]()<>#*_~])")
_HASHTAG = re.compile(r"(?<![\w/&#])#(\w+)")


def _escaped(text: str) -> str:
    return _RESERVED.sub(r"\\\1", text)


def _is_word(tag: str) -> bool:
    """LinkedIn makes no hashtag of a number alone."""
    return any(letter.isalpha() for letter in tag)


def little_text(text: str) -> str:
    """``text`` so that LinkedIn shows it as it was written."""
    parts: list[str] = []
    end = 0
    for found in _HASHTAG.finditer(text):
        if not _is_word(found[1]):
            continue
        parts.append(_escaped(text[end : found.start()]))
        parts.append(rf"{{hashtag|\#|{_escaped(found[1])}}}")
        end = found.end()
    parts.append(_escaped(text[end:]))
    return "".join(parts)


__all__ = ["little_text"]
