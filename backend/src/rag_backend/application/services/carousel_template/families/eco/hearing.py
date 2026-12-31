"""A text taken apart: its sentences, its clauses and its whole words."""

from __future__ import annotations

import re
import unicodedata

from .words import SHORTENED, Words

_BREAK = re.compile(
    r"(\S*)([.!?\u2026]+)[\"\u201d\u2019)]*\s+(?=[\"\u201c\u2018(]?[A-ZÀ-Þ])"
)
_CLAUSE = re.compile(r"[,;:()\u2013\u2014]")
_LETTERS = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
_AROUND = " .,;:!?\u2026\"\u201c\u201d\u2018\u2019'()[]\u2013\u2014"
_SHORT_NOT = ("n't", "n\u2019t")
_ASKS = "?"


def loose(word: str) -> str:
    """A word to compare: small letters, without accents and what stands around it."""
    parts = unicodedata.normalize("NFD", word.strip(_AROUND).lower())
    return "".join(each for each in parts if not unicodedata.combining(each))


def sentences(text: str) -> list[str]:
    """The sentences of ``text``; one that may go on after a point is not parted."""
    found, start = [], 0
    for end in _BREAK.finditer(text):
        if loose(end.group(1)) not in SHORTENED:
            found.append(text[start : end.end()].strip())
            start = end.end()
    return [each for each in (*found, text[start:].strip()) if each]


def clauses(text: str) -> list[str]:
    """What stands between the commas and other pauses of ``text``."""
    return _CLAUSE.split(text)


def tokens(text: str) -> list[str]:
    """The words of ``text``, whole, without what stands around them."""
    return [word for each in text.split() if (word := each.strip(_AROUND))]


def in_letters(word: str) -> bool:
    """Whether a word is written in letters only, so that nothing of it is a number."""
    return _LETTERS.fullmatch(word) is not None


def has(text: str, words: Words) -> bool:
    """Whether one of ``words`` is said, or an English "not" within another word."""
    return any(
        loose(each) in words or each.lower().endswith(_SHORT_NOT)
        for each in tokens(text)
    )


def is_said(part: str, sentence: str) -> bool:
    """Whether ``part`` is in ``sentence`` with all of its words whole."""
    words, own = tokens(sentence), tokens(part)
    return part in sentence and any(
        words[at : at + len(own)] == own for at in range(len(words))
    )


def is_question(sentence: str) -> bool:
    """Whether ``sentence`` asks something."""
    return _ASKS in sentence


__all__ = [
    "clauses",
    "has",
    "in_letters",
    "is_question",
    "is_said",
    "loose",
    "sentences",
    "tokens",
]
