"""Find an author's own Portuguese phrases left in an English text. Pure.

The phrases come from the voice, so a dish or a borrowed word is never judged. One that
is Portuguese for sure is named wherever it stands. One that says nothing about its
language ("gente", but also "real") is only named where it calls the reader: the first
word of a sentence, with a comma after it, in a text whose Portuguese has it too.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Iterator

from rag_backend.domain.language_parity import plain_text
from rag_backend.domain.text_language import (
    shows_portuguese_only,
    without_quotes_and_addresses,
)

_SEPARATORS = re.compile(r"[;\n]")
_OUTER_MARKS = " .,!?:\"'\u2026"
_SENTENCE_ENDS = ".!?:\u2026\u2014"
_CALLS = re.compile(r"\s*[,!]")


def _bare(text: str) -> str:
    """``text`` without accents, its capitals kept."""
    split = unicodedata.normalize("NFKD", text)
    return "".join(each for each in split if not unicodedata.combining(each))


def _each(phrases: Iterable[str]) -> Iterator[str]:
    """The phrases one by one; a voice may keep several in one line."""
    for line in phrases:
        for part in _SEPARATORS.split(line):
            if phrase := plain_text(part).strip(_OUTER_MARKS):
                yield phrase


def _places(phrase: str, text: str) -> Iterator[re.Match[str]]:
    """Where ``text`` has the whole words of ``phrase``."""
    words = r"\s+".join(re.escape(word) for word in _bare(phrase).split())
    yield from re.finditer(rf"(?<![\w-]){words}(?![\w-])", text, re.IGNORECASE)


def _begins_sentence(found: re.Match[str]) -> bool:
    before = found.string[: found.start()].rstrip()
    return not before or before[-1] in _SENTENCE_ENDS


def _is_name(found: re.Match[str]) -> bool:
    """Capitals where a sentence has none; a text all in capitals says nothing."""
    if found.string.isupper():
        return False
    first, *others = found.group().split()
    capitals = [word[0].isupper() for word in others]
    return any(capitals) or (first[0].isupper() and not _begins_sentence(found))


def _is_left(phrase: str, portuguese: str, english: str) -> bool:
    places = [each for each in _places(phrase, english) if not _is_name(each)]
    if shows_portuguese_only(phrase):
        return bool(places)
    if len(phrase.split()) > 1 or not any(_places(phrase, portuguese)):
        return False
    return any(
        _begins_sentence(each) and _CALLS.match(english, each.end()) for each in places
    )


def left_phrases(portuguese: str, english: str, phrases: Iterable[str]) -> list[str]:
    """The ``phrases`` of the voice that the ``english`` text says in Portuguese."""
    source = _bare(plain_text(portuguese))
    read = _bare(plain_text(without_quotes_and_addresses(english)))
    return [
        phrase
        for phrase in dict.fromkeys(_each(phrases))
        if _is_left(phrase, source, read)
    ]


__all__ = ["left_phrases"]
