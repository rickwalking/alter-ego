"""Whether a rewritten text still names the same people, places and numbers.

It compares what can be compared without a model: the numbers and the names. Who did
what to whom is for the prompts and the reader.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
_SENTENCE = re.compile(r"(?<=[.!?:])\s+|\n+")


@dataclass(frozen=True)
class FactChanges:
    """What a rewrite lost, and what nobody gave it: names, numbers and rule words."""

    lost: tuple[str, ...] = ()
    added: tuple[str, ...] = ()

    def __add__(self, other: FactChanges) -> FactChanges:
        return FactChanges(self.lost + other.lost, self.added + other.added)

    def __bool__(self) -> bool:
        return bool(self.lost or self.added)


NO_CHANGES = FactChanges()


@dataclass(frozen=True)
class KnownFacts:
    """What may come into a text: its ``plan``, and names of the whole carousel."""

    plan: tuple[str, ...]
    names: tuple[str, ...] = ()


def _numbers(text: str) -> set[str]:
    return set(_NUMBER.findall(text))


def _words(text: str) -> set[str]:
    return {word.casefold() for word in _WORD.findall(text)}


def _names(text: str) -> set[str]:
    """The words with a capital that does not come from the start of a sentence."""
    found: set[str] = set()
    for sentence in _SENTENCE.split(text):
        words = _WORD.findall(sentence)
        found |= {word for word in words[1:] if word[0].isupper()}
    return found


def _unknown(names: set[str], text: str) -> set[str]:
    words = _words(text)
    return {name for name in names if name.casefold() not in words}


def changed_facts(before: str, after: str, known: KnownFacts) -> FactChanges:
    """What ``after`` lost of ``before``, and what it says that is not ``known``."""
    given = "\n".join((before, *known.plan))
    names = "\n".join((given, *known.names))
    lost = _numbers(before) - _numbers(after) | _unknown(_names(before), after)
    added = _numbers(after) - _numbers(given) | _unknown(_names(after), names)
    return FactChanges(tuple(sorted(lost)), tuple(sorted(added)))


def keeps_facts(before: str, after: str, plan: Iterable[str]) -> bool:
    """Whether ``after`` has every name and number of ``before`` and none of its own.

    What the ``plan`` of the text says may come in.
    """
    return not changed_facts(before, after, KnownFacts(tuple(plan)))


__all__ = ["NO_CHANGES", "FactChanges", "KnownFacts", "changed_facts", "keeps_facts"]
