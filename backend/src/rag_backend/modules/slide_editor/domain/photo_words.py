"""The words a photo is looked for with, and whether a photo is about them."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

_WORD = re.compile(r"\w+")
_SMALL_WORDS = frozenset({
    *("a", "o", "e", "as", "os", "um", "uma", "de", "da", "do", "das", "dos"),
    *("em", "no", "na", "para", "por", "com"),
    *("the", "of", "and", "in", "on", "at", "for"),
})
_STEM_LEAST = 4
"""A word this short must be there as it is; a longer one may end otherwise."""


@dataclass(frozen=True)
class PhotoWords:
    """What a person typed; ``english`` says the same for libraries that need it.

    A name keeps its words: a photo of "Avenida Paulista" is seldom called
    "Paulista Avenue".
    """

    own: str
    english: str | None = None
    is_name: bool = False
    is_portuguese: bool = True
    is_certain: bool = field(default=False, compare=False)
    """Whether an article in Portuguese is about it, not a list of namesakes."""

    @property
    def was_portuguese(self) -> bool:
        """Whether the words are Portuguese for something English calls otherwise."""
        english = self.english or self.own
        return self.is_certain and english.casefold() != self.own.casefold()

    @property
    def abroad(self) -> str:
        """The words for a library with photos in many languages, mostly English."""
        return self.own if self.is_name else self.in_english

    @property
    def in_english(self) -> str:
        """The words for a library in English."""
        return self.english or self.own

    def are_in(self, about: str) -> bool:
        """Whether ``about`` has every word that counts, in one of the languages."""
        there = _plain(about)
        return any(_all_in(each, there) for each in (self.own, self.english) if each)

    def are_only_own_in(self, about: str) -> bool:
        """Whether ``about`` has the Portuguese word, but not the good English one."""
        if self.is_name or not self.was_portuguese:
            return False
        return not _all_in(self.in_english, _plain(about))

    def are_subject_of(self, about: str) -> bool:
        """Whether a line of ``about``, a title or a keyword, is the subject itself.

        "House" is the subject of "The House", not of "House Hearing". Several lines
        may say it together. A name says enough wherever it stands.
        """
        if self.is_name and _all_in(self.own, _plain(about)):
            return True
        lines = [_plain(line) for line in about.splitlines()]
        return any(
            _all_in(each, _only(_plain(each), lines))
            for each in (self.own, self.english)
            if each
        )


def main_words(text: str) -> list[str]:
    """The words of ``text`` that say what it is about."""
    return [each for each in _WORD.findall(text) if each.lower() not in _SMALL_WORDS]


def _plain(text: str) -> list[str]:
    apart = unicodedata.normalize("NFKD", text.lower())
    bare = "".join(sign for sign in apart if not unicodedata.combining(sign))
    return main_words(bare)


def _all_in(wanted: str, there: list[str]) -> bool:
    words = _plain(wanted)
    return bool(words) and all(
        any(_same(word, each) for each in there) for word in words
    )


def _only(wanted: list[str], lines: list[list[str]]) -> list[str]:
    """The words of the lines that say nothing but ``wanted``."""
    return [
        word
        for line in lines
        if all(any(_same(each, word) for each in wanted) for word in line)
        for word in line
    ]


def _same(word: str, other: str) -> bool:
    """Equal but for the end: "vacina" is in "vacinas", "meet" is not "meeting"."""
    if len(word) <= _STEM_LEAST:
        return other in {word, f"{word}s"}
    stem = word[: max(_STEM_LEAST, len(word) - 1)]
    return other.startswith(stem) and len(other) <= len(word) + 2


__all__ = ["PhotoWords", "main_words"]
