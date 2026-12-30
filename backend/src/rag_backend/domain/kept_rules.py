"""Whether a rewritten text still says the same rules, by its rule words.

A ban, a negation, a hedge, a condition, an exception, a limit or an obligation of the
old text must have a wording of its kind in the same part of the new one, and the new
text may not bring "always", "guarantees" or "never". When in doubt it finds a change: a
try more costs less than a softer rule. It counts words of a kind. To whom a rule
applies, and an instruction that became a statement, are for the prompts and the reader.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from itertools import zip_longest

from rag_backend.domain.constants.news_quotes import LOCALE_EN, LOCALE_PT
from rag_backend.domain.constants.rule_kinds import (
    AbsoluteKind,
    AbsoluteWords,
    RuleKind,
    RuleWords,
)
from rag_backend.domain.constants.rule_words_en import (
    ABSOLUTE_WORDS_EN,
    RULE_WORDS_EN,
)
from rag_backend.domain.constants.rule_words_pt import (
    ABSOLUTE_WORDS_PT,
    DOUBLE_NEGATION_PT,
    RULE_WORDS_PT,
)
from rag_backend.domain.kept_facts import NO_CHANGES, FactChanges

_WORDS: dict[str, tuple[RuleWords, AbsoluteWords]] = {
    LOCALE_PT: (RULE_WORDS_PT, ABSOLUTE_WORDS_PT),
    LOCALE_EN: (RULE_WORDS_EN, ABSOLUTE_WORDS_EN),
}
_DENIALS = frozenset({
    RuleKind.BAN,
    RuleKind.MAY_NOT,
    RuleKind.COULD_NOT,
    RuleKind.WAIVED,
    RuleKind.VOID,
    RuleKind.LOSS,
    RuleKind.EXCLUDED,
    RuleKind.NEGATION,
})
_STANDS_IN = {RuleKind.HEDGE: RuleKind.ENABLES}
_NOT_COMPARED = frozenset({RuleKind.NEUTRAL, RuleKind.NEGATION, *_STANDS_IN.values()})
_FREQUENCY = frozenset({
    RuleKind.NEUTRAL,
    RuleKind.SOMETIMES,
    RuleKind.USUAL,
    RuleKind.RARELY,
})
_MARKS = re.compile(r"\*\*|</?strong>", re.IGNORECASE)
_SPACES = re.compile(r"[^\S\n]+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")
_DOUBLE_NEGATION = re.compile(DOUBLE_NEGATION_PT, re.IGNORECASE)
_READ = "_"
_CURLY, _STRAIGHT = "\u2019", "'"
_TOLD = '"{word}" ({sentence})'


@dataclass(frozen=True)
class _Found:
    """One rule word, its kind, and the sentence it stands in."""

    kind: StrEnum
    word: str
    sentence: str

    @property
    def told(self) -> str:
        return _TOLD.format(word=self.word, sentence=self.sentence)


@cache
def _pattern(alternatives: tuple[str, ...]) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w)(?:{'|'.join(alternatives)})(?!\w)", re.IGNORECASE)


def _plain(text: str) -> str:
    bare = _MARKS.sub("", unicodedata.normalize("NFC", text))
    return _SPACES.sub(" ", bare.replace(_CURLY, _STRAIGHT)).strip()


def _sentence_at(text: str, position: int) -> str:
    start = 0
    for end in _SENTENCE_END.finditer(text):
        if end.end() > position:
            return text[start : end.start()].strip()
        start = end.end()
    return text[start:].strip()


def _blank(match: re.Match[str]) -> str:
    return _READ * len(match.group())


def _second_negation_blank(match: re.Match[str]) -> str:
    kept = match.group(1)
    return kept + _READ * (len(match.group()) - len(kept))


def _found(text: str, match: re.Match[str], kind: StrEnum) -> _Found:
    return _Found(kind, match.group().strip(), _sentence_at(text, match.start()))


def _rules_of(text: str, words: RuleWords) -> list[_Found]:
    """The rule words of the text; what one kind took is not read as another."""
    left = _DOUBLE_NEGATION.sub(_second_negation_blank, text)
    found: list[_Found] = []
    for kind, alternatives in words:
        pattern = _pattern(alternatives)
        found += [_found(text, match, kind) for match in pattern.finditer(left)]
        left = pattern.sub(_blank, left)
    return found


def _absolutes_of(text: str, words: tuple[RuleWords, AbsoluteWords]) -> list[_Found]:
    """The promises of the text; "almost always" and "not always" are none."""
    rules, absolutes = words
    left = text
    for kind, alternatives in rules:
        if kind in _FREQUENCY:
            left = _pattern(alternatives).sub(_blank, left)
    return [
        _found(text, match, kind)
        for kind, alternatives in absolutes
        for match in _pattern(alternatives).finditer(left)
    ]


def _missing(before: Sequence[_Found], after: Sequence[_Found]) -> list[_Found]:
    """The words of ``before`` with no match in ``after``, when it has fewer."""
    if len(before) <= len(after):
        return []
    there = Counter(each.word.casefold() for each in after)
    gone: list[_Found] = []
    for each in before:
        word = each.word.casefold()
        if there[word]:
            there[word] -= 1
        else:
            gone.append(each)
    return gone


def _of(found: Sequence[_Found], kinds: frozenset[RuleKind]) -> list[_Found]:
    return [each for each in found if each.kind in kinds]


def _lost_of(
    kind: RuleKind, before: Sequence[_Found], after: Sequence[_Found]
) -> list[_Found]:
    """The words of a kind that went, unless a looser wording took their place.

    "Allows" may replace a "may". It often says only what a thing is for, so its own
    loss is none.
    """
    lost = _missing(_of(before, frozenset({kind})), _of(after, frozenset({kind})))
    looser = frozenset({kind, _STANDS_IN.get(kind, kind)})
    return lost if len(_of(after, looser)) < len(_of(before, looser)) else []


def _lost_in(before: str, after: str, words: RuleWords) -> list[_Found]:
    old, new = _rules_of(before, words), _rules_of(after, words)
    lost: list[_Found] = []
    for kind in RuleKind:
        if kind not in _NOT_COMPARED:
            lost += _lost_of(kind, old, new)
    if any(each.kind in _DENIALS for each in lost):
        return lost
    return lost + _missing(_of(old, _DENIALS), _of(new, _DENIALS))


def _promises(
    before: str, after: str, words: tuple[RuleWords, AbsoluteWords]
) -> FactChanges:
    """The promises that came in, and each "always" or "never" that went."""
    old, new = _absolutes_of(before, words), _absolutes_of(after, words)
    lost: list[_Found] = []
    brought: list[_Found] = []
    for kind in AbsoluteKind:
        had = [each for each in old if each.kind is kind]
        has = [each for each in new if each.kind is kind]
        brought += _missing(has, had)
        if kind is not AbsoluteKind.GUARANTEE:
            lost += _missing(had, has)
    return FactChanges(_told(lost), _told(brought))


def _told(found: Sequence[_Found]) -> tuple[str, ...]:
    return tuple(each.told for each in found)


def _unique(told: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(told))


def changed_rules(
    before: Sequence[str], after: Sequence[str], locale: str
) -> FactChanges:
    """The rule words ``after`` lost, and the promises it brought, with their sentence.

    Both are the parts of one slide in the same order, each compared with its own.
    """
    words = _WORDS[locale]
    changes = NO_CHANGES
    for old, new in zip_longest(before, after, fillvalue=""):
        pair = _plain(old), _plain(new)
        changes += FactChanges(_told(_lost_in(*pair, words[0])))
        changes += _promises(*pair, words)
    return FactChanges(*map(_unique, (changes.lost, changes.added)))


__all__ = ["changed_rules"]
