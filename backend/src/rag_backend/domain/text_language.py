"""Whether a short text is written in Portuguese or in English. Pure.

A title has few words, so it is only called the other language with two signs of it, one
of them a word that carries a sentence ("I", "my", "when"; "eu", "não", "quando"), and
none of its own. Names, quoted words, addresses, acronyms and the terms both languages
use are not read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from rag_backend.domain.constants.carousel_autofix import PORTUGUESE_ACCENTS
from rag_backend.domain.constants.text_language import (
    ENGLISH_ENDINGS,
    ENGLISH_STRONG,
    ENGLISH_WEAK,
    MIN_ENDING_WORD_CHARS,
    MIN_LANGUAGE_SIGNS,
    MIN_LANGUAGE_WORDS,
    MIXED_LANGUAGE_SHARE,
    PORTUGUESE_ENDINGS,
    PORTUGUESE_STRONG,
    PORTUGUESE_WEAK,
    SHARED_TERMS,
)
from rag_backend.domain.language_parity import is_name, plain_text

_ADDRESS = re.compile(r"https?://\S+|[@#]\w+|\b[\w-]+(?:\.[\w-]+)+\b")
_QUOTED = re.compile(r"[\"\u201c\u00ab][^\"\u201d\u00bb]*[\"\u201d\u00bb]")
_TERM_GAP = r"[\s-]+"
_TERMS = re.compile(
    r"\b(?:" + "|".join(term.replace(" ", _TERM_GAP) for term in SHARED_TERMS) + r")\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?")


@dataclass(frozen=True)
class _Words:
    """The words and endings only one language has."""

    strong: frozenset[str]
    weak: frozenset[str]
    endings: tuple[str, ...]

    def signs(self, words: list[str]) -> int:
        """How many different words show this language."""
        return sum(
            word in self.strong
            or word in self.weak
            or (len(word) >= MIN_ENDING_WORD_CHARS and word.endswith(self.endings))
            for word in set(words)
        )


_ENGLISH = _Words(ENGLISH_STRONG, ENGLISH_WEAK, ENGLISH_ENDINGS)
_PORTUGUESE = _Words(PORTUGUESE_STRONG, PORTUGUESE_WEAK, PORTUGUESE_ENDINGS)


def without_shared_terms(text: str) -> str:
    """The text without the English terms Portuguese uses as they are."""
    return _TERMS.sub(" ", text)


def without_quotes_and_addresses(text: str) -> str:
    """The text without quoted words, links, handles and hashtags."""
    return _QUOTED.sub(" ", _ADDRESS.sub(" ", text))


def shows_portuguese_only(phrase: str) -> bool:
    """True when a word or an accent of ``phrase`` is Portuguese and none is English.

    A word with a hyphen is one word: the "e" of "e-commerce" is no sign.
    """
    folded = phrase.casefold()
    words = folded.split()
    if _ENGLISH.signs(words):
        return False
    accented = any(char in PORTUGUESE_ACCENTS for char in folded)
    return accented or _PORTUGUESE.signs(words) > 0


def _read(text: str) -> list[str]:
    """The words that can tell a language."""
    kept = plain_text(text)
    for pattern in (_ADDRESS, _QUOTED, _TERMS):
        kept = pattern.sub(" ", kept)
    found = [word.replace("\u2019", "'") for word in _WORD.findall(kept)]
    return [word.casefold() for word in found if len(word) == 1 or not word.isupper()]


def _is(text: str, language: _Words, other: _Words) -> bool:
    words = _read(text)
    if len(words) < MIN_LANGUAGE_WORDS or is_name(text):
        return False
    signs, others = language.signs(words), other.signs(words)
    return (
        signs >= MIN_LANGUAGE_SIGNS
        and not language.strong.isdisjoint(words)
        and signs > others * MIXED_LANGUAGE_SHARE
    )


def reads_as_english(text: str) -> bool:
    """True when nothing but English explains the text."""
    return _is(text, _ENGLISH, _PORTUGUESE)


def reads_as_portuguese(text: str) -> bool:
    """True when nothing but Portuguese explains the text."""
    return _is(text, _PORTUGUESE, _ENGLISH)


__all__ = [
    "reads_as_english",
    "reads_as_portuguese",
    "shows_portuguese_only",
    "without_quotes_and_addresses",
    "without_shared_terms",
]
