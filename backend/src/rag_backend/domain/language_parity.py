"""Whether a text says the same in Portuguese and in English. Pure.

No model is asked: a text that is missing, copied, or that gives other figures, asks a
question only once or drops half of itself is told apart by its characters.
"""

from __future__ import annotations

import re
from decimal import Decimal
from itertools import pairwise

from rag_backend.domain.constants.language_parity import (
    FIGURE_WORDS,
    GAP_FIGURES,
    GAP_NONE,
    GAP_QUESTION,
    GAP_SIZE,
    HALF_WORDS,
    MIN_SIZE_CHARS,
    MIN_SIZE_SHARE,
    NAME_PARTICLES,
    SCALE_LETTERS,
    SCALE_WORDS,
)

_MARKS = re.compile(r"</?strong>|\*\*", re.IGNORECASE)
_FIGURE = re.compile(
    r"(?<![^\W_])(?P<figure>\d+(?:[.,]\d+)*)"
    r"(?:(?P<letter>[kKMBT])(?!\w)|[ \t\u00a0-]?(?P<scale>"
    + "|".join(sorted(SCALE_WORDS, key=len, reverse=True))
    + r")(?!\w))?",
    re.IGNORECASE,
)
_THOUSANDS = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
_WORD = re.compile(r"[^\W\d_]+")
_SPACE = re.compile(r"\s+")
_SEPARATORS = re.compile(r"[.,]")
_VALUES_OF_WORD: dict[str, frozenset[str]] = {
    word: frozenset(value for value, words in FIGURE_WORDS.items() if word in words)
    for each in FIGURE_WORDS.values()
    for word in each
}
_QUESTION = "?"


def plain_text(text: str) -> str:
    """The text without emphasis marks, on one line."""
    return _SPACE.sub(" ", _MARKS.sub("", text)).strip()


def _value(figure: str) -> str:
    """A figure without its thousands separators, its decimals after a point."""
    if _THOUSANDS.fullmatch(figure):
        return str(int(_SEPARATORS.sub("", figure)))
    whole, *decimals = _SEPARATORS.split(figure)
    kept = "".join(decimals).rstrip("0")
    number = str(int(whole))
    return f"{number}.{kept}" if kept else number


def _scaled(value: str, scale: int) -> str:
    """``value`` times ``scale``, written like any other figure."""
    return f"{(Decimal(value) * scale).normalize():f}"


def _figure(found: re.Match[str]) -> str:
    """The value of a figure with its scale: "8 mil" is 8000, "1.5M" is 1500000."""
    word, letter = found["scale"], found["letter"]
    scale = SCALE_WORDS[word.casefold()] if word else SCALE_LETTERS.get(letter or "", 1)
    return _scaled(_value(found["figure"]), scale)


def _figures(text: str) -> frozenset[str]:
    return frozenset(_figure(found) for found in _FIGURE.finditer(text))


def _counted(word: str) -> frozenset[str]:
    """The figures a word counts before a scale: "a" million, "meio" milhão."""
    if word in HALF_WORDS:
        return frozenset({"0.5"})
    return _VALUES_OF_WORD.get(word, frozenset())


def _said_in_words(text: str) -> frozenset[str]:
    words = _WORD.findall(text.casefold())
    values = [_VALUES_OF_WORD.get(word, frozenset()) for word in words]
    scaled = [
        {_scaled(value, SCALE_WORDS[scale]) for value in _counted(word)}
        for word, scale in pairwise(word for word in words if word != "a")
        if scale in SCALE_WORDS
    ]
    ones = {str(SCALE_WORDS[word]) for word in words if word in SCALE_WORDS}
    return frozenset().union(*values, *scaled, ones)


def _only_in(text: str, other: str) -> list[str]:
    """The figures ``text`` gives and ``other`` gives neither in digits nor in words."""
    missing = _figures(text) - _figures(other) - _said_in_words(other)
    return sorted(missing)


def is_name(text: str) -> bool:
    """True for a text of names only, which both languages write the same way."""
    words = _WORD.findall(plain_text(text))
    telling = [word for word in words if word.casefold() not in NAME_PARTICLES]
    return all(word[0].isupper() for word in telling)


def is_copied(portuguese: str, english: str) -> bool:
    """True when the English text is the Portuguese one and not just a name."""
    pt, en = plain_text(portuguese), plain_text(english)
    return bool(pt) and pt.casefold() == en.casefold() and not is_name(pt)


def _drops_a_part(portuguese: str, english: str) -> bool:
    sizes = sorted((len(portuguese), len(english)))
    return sizes[1] >= MIN_SIZE_CHARS and sizes[0] < sizes[1] * MIN_SIZE_SHARE


def difference(portuguese: str, english: str) -> str:
    """What one language says and the other does not; empty when nothing shows."""
    pt, en = plain_text(portuguese), plain_text(english)
    only_pt, only_en = _only_in(pt, en), _only_in(en, pt)
    if only_pt or only_en:
        return GAP_FIGURES.format(
            pt=", ".join(only_pt) or GAP_NONE, en=", ".join(only_en) or GAP_NONE
        )
    if (_QUESTION in pt) != (_QUESTION in en):
        return GAP_QUESTION
    return GAP_SIZE if _drops_a_part(pt, en) else ""


__all__ = ["difference", "is_copied", "is_name", "plain_text"]
