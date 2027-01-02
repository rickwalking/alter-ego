"""Find the parts of a company's documents that speak about a subject. Pure.

Words are compared without accents, endings and filler. A part counts when it has a word
of the subject. The words around it, and how rare each word is, say which are best.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass

PASSAGE_CHARS = 1_200
MOST_PASSAGES = 12
MOST_DOCUMENTS = 3
_WORD = re.compile(r"[a-z0-9]{3,}")
_BREAKS = ("\n\n", "\n", ". ", "! ", "? ", " ")
_STEM = 6
_PLURAL = "s"
_FILLER = frozenset(
    re.findall(
        r"\w+",
        """
        about ainda also aos apos aqui are ate com como cada das dos ela elas ele eles
        entre era essa esse esta estao este foi for from had has have how isso isto
        mais mas mesmo muito nao nas nem nos nossa nosso num numa not our para pela
        pelo por pode podem porque qual quais quando quanto que quem sao sem ser seu
        seus sua suas sobre tem that the their them they this toda todo todos uma umas
        uns was what when where which who will with you your voce voces
        """,
    )
)


@dataclass(frozen=True)
class Wanted:
    """What to look for: the subject, and what was said around it.

    ``known`` are texts that are there already, so nothing of them comes twice.
    """

    subject: str
    around: str = ""
    known: tuple[str, ...] = ()


@dataclass(frozen=True)
class StoredText:
    """The name and the whole text of one document."""

    title: str
    text: str


@dataclass(frozen=True)
class FoundText:
    """What was found in one document, in the order of the document."""

    title: str
    passages: tuple[str, ...]


@dataclass(frozen=True)
class _Part:
    document: int
    position: int
    text: str
    words: Counter[str]


def stems(text: str) -> list[str]:
    """The words that carry meaning, in a form that ignores accents and endings."""
    plain = unicodedata.normalize("NFKD", text.casefold())
    bare = "".join(each for each in plain if not unicodedata.combining(each))
    return [
        word.removesuffix(_PLURAL)[:_STEM]
        for word in _WORD.findall(bare)
        if word not in _FILLER
    ]


def _cut(text: str) -> int:
    """Where a part that is too long ends: after a paragraph, a sentence or a word."""
    for mark in _BREAKS:
        place = text.rfind(mark, PASSAGE_CHARS // 2, PASSAGE_CHARS)
        if place >= 0:
            return place + len(mark)
    return PASSAGE_CHARS


def split_passages(text: str) -> list[str]:
    """The text in parts of a few paragraphs, each character in one of them."""
    parts, start = [], 0
    while start < len(text):
        rest = text[start : start + PASSAGE_CHARS]
        end = len(rest) if len(text) - start <= PASSAGE_CHARS else _cut(rest)
        if part := rest[:end].strip():
            parts.append(part)
        start += end
    return parts


def _parts(documents: Sequence[StoredText], known: Collection[str]) -> list[_Part]:
    return [
        _Part(number, position, text, Counter(stems(text)))
        for number, document in enumerate(documents)
        for position, text in enumerate(split_passages(document.text))
        if not any(text in each for each in known)
    ]


def _best(parts: Sequence[_Part], wanted: Wanted) -> list[_Part]:
    """The parts with a word of the subject, the best first."""
    subject = set(stems(wanted.subject))
    asked = subject | set(stems(wanted.around))
    held = Counter(word for part in parts for word in asked & part.words.keys())

    def worth(part: _Part) -> float:
        return sum(
            (2 if word in subject else 1)
            * math.log(1 + len(parts) / held[word])
            * part.words[word]
            / (part.words[word] + 1)
            for word in asked & part.words.keys()
        )

    about = [part for part in parts if subject & part.words.keys()]
    return sorted(about, key=worth, reverse=True)


def find_passages(
    documents: Sequence[StoredText], wanted: Wanted, most: int = MOST_PASSAGES
) -> tuple[FoundText, ...]:
    """The best parts about ``wanted``, by document; empty when none has its words."""
    taken: dict[int, list[_Part]] = {}
    for part in _best(_parts(documents, wanted.known), wanted)[:most]:
        if part.document in taken or len(taken) < MOST_DOCUMENTS:
            taken.setdefault(part.document, []).append(part)
    return tuple(
        FoundText(
            documents[number].title,
            tuple(part.text for part in sorted(found, key=lambda each: each.position)),
        )
        for number, found in taken.items()
    )


__all__ = [
    "MOST_DOCUMENTS",
    "MOST_PASSAGES",
    "PASSAGE_CHARS",
    "FoundText",
    "StoredText",
    "Wanted",
    "find_passages",
    "split_passages",
    "stems",
]
