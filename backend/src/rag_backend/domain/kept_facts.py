"""Whether a rewritten text still names the same people, places and numbers.

It compares what can be compared without a model: the numbers and the names. Who did
what to whom is for the prompts and the reader.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
_SENTENCE = re.compile(r"(?<=[.!?:])\s+|\n+")


def _numbers(text: str) -> set[str]:
    return set(_NUMBER.findall(text))


def _words(text: str) -> set[str]:
    return {word.casefold() for word in _WORD.findall(text)}


def _names(text: str) -> set[str]:
    """The words with a capital that does not come from the start of a sentence."""
    found: set[str] = set()
    for sentence in _SENTENCE.split(text):
        words = _WORD.findall(sentence)
        found |= {word.casefold() for word in words[1:] if word[0].isupper()}
    return found


def keeps_facts(before: str, after: str, plan: Iterable[str]) -> bool:
    """Whether ``after`` has every name and number of ``before`` and none of its own.

    What the ``plan`` of the text says may come in.
    """
    known = "\n".join((before, *plan))
    if not _numbers(before) <= _numbers(after) <= _numbers(known):
        return False
    return _names(before) <= _words(after) and _names(after) <= _words(known)


__all__ = ["keeps_facts"]
