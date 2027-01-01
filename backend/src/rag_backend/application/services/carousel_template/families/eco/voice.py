"""What a slide says aloud: one word to echo, one statement, or a rule struck out.

All of it is taken from the slide's own words by fixed rules, so the same texts always
give the same drawing. Whatever could say something else on its own is left alone, and
the slide is then drawn without it.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import partial

from rag_backend.application.services.carousel_template.families.kit import (
    FamilySlide,
    bold_parts,
    plain_text,
)

from .hearing import (
    clauses,
    has,
    in_letters,
    is_question,
    is_said,
    loose,
    sentences,
    tokens,
)
from .words import Speech, speech_of

_SHORTEST, _LONGEST = 4, 13
_STEM, _ENDING = 5, 2
"""Two words this alike at their start, with so few letters more, are one word."""

_PLURALS = ("", "s", "es")
_DONE = ("ado", "ada", "ados", "adas", "ido", "ida", "idos", "idas", "ed", "ing")
"""How a word ends that says what happened to another one."""

_STATEMENT = (4, 22)
_STATEMENT_WORDS = 4
_LEAST_ENDING = 3
_RULE = (6, 44)


def _alike(first: str, second: str) -> bool:
    """Whether both are the same word, or forms of it."""
    short, long = sorted((first, second), key=len)
    if first == second:
        return True
    stem = short[: max(_STEM, len(short) - 1)]
    is_long = len(short) >= _STEM and len(long) - len(short) <= _ENDING
    return is_long and long.startswith(stem)


def _is_plural(first: str, second: str) -> bool:
    """Whether both are the same word, one of them or many."""
    short, long = sorted((first, second), key=len)
    return any(short + each == long for each in _PLURALS)


def _rest(slide: FamilySlide) -> list[str]:
    """The sentences of every other text of the slide."""
    points = [part for each in slide.points for part in (each.title, each.body)]
    quoted = [slide.quote.words] if slide.quote else []
    texts = (slide.body, slide.extra, *points, *quoted)
    return [part for each in texts for part in sentences(plain_text(each))]


def _is_name_part(words: Sequence[str], at: int) -> bool:
    """Whether the word is one of a name's: it would be another one alone."""
    beside = (*words[max(0, at - 1) : at], *words[at + 1 : at + 2])
    is_name = at > 0 and words[at][0].isupper()
    return is_name and any(each[0].isupper() for each in beside)


@dataclass(frozen=True)
class _Word:
    """A word of a title and its place; ``is_strict`` asks to hear the very same."""

    text: str
    place: int
    is_strict: bool

    def is_in(self, other: str) -> bool:
        """Whether ``other`` says it too."""
        same = _is_plural if self.is_strict else _alike
        return same(loose(self.text), loose(other))


def _can_echo(word: str, speech: Speech) -> bool:
    bare = loose(word)
    silent = speech.common | speech.turners | speech.limits | speech.quiet
    fits = _SHORTEST <= len(word) <= _LONGEST and in_letters(word)
    return fits and bare not in silent


def _words_of(slide: FamilySlide, speech: Speech) -> Iterator[_Word]:
    """The words of the title that mean the same on their own, in order.

    The first word of a sentence is often an order, and a word may say what happened to
    another one: both have to be heard again just as they are.
    """
    place = 0
    for sentence in sentences(plain_text(slide.heading)):
        words = tokens(sentence)
        for at, word in enumerate(words):
            place += 1
            if has(sentence, speech.turners) or _is_name_part(words, at):
                continue
            if _can_echo(word, speech):
                yield _Word(word, place, at == 0 or loose(word).endswith(_DONE))


def _times(word: _Word, said: Sequence[str], speech: Speech) -> int:
    """How often the slide says the word; never where the words around turn it."""
    found = 0
    for clause in (each for sentence in said for each in clauses(sentence)):
        here = sum(word.is_in(each) for each in tokens(clause))
        if here and has(clause, speech.turners):
            return 0
        found += here
    return found


def echo_word(slide: FamilySlide) -> str:
    """The word of the title that the slide says again; nothing without one.

    A word in bold comes first, then the one said most, then the last of the title,
    where its weight is.
    """
    speech = speech_of(slide.language)
    said = sentences(plain_text(slide.heading)) + _rest(slide)
    bold = [each for part in bold_parts(slide.body) for each in tokens(part)]

    def weight(word: _Word) -> tuple[bool, int, int]:
        return any(map(word.is_in, bold)), _times(word, said, speech), word.place

    heard = [each for each in _words_of(slide, speech) if weight(each)[1] > 1]
    best = max(heard, key=weight, default=None)
    return best.text if best else ""


def _stands_alone(part: str, speech: Speech, sentence: str) -> bool:
    """Whether ``part`` says on its own what ``sentence`` says with it."""
    before, _, after = sentence.partition(part)
    own = before + part + clauses(after)[0]
    turned = has(own, speech.turners) or has(sentence, speech.limits)
    return not (turned or is_question(sentence))


def _is_statement(part: str, speech: Speech) -> bool:
    words = tokens(part)
    least, most = _STATEMENT
    if not words or not least <= len(part) <= most or len(words) > _STATEMENT_WORDS:
        return False
    last = loose(words[-1])
    ends_well = last not in speech.common and len(last) >= _LEAST_ENDING
    return all(map(in_letters, words)) and ends_well and not has(part, speech.quiet)


def statement(slide: FamilySlide) -> str:
    """The first words in bold that say the same on their own; nothing without any."""
    speech = speech_of(slide.language)
    every = sentences(plain_text(slide.body))
    for part in bold_parts(slide.body):
        words = " ".join(part.split()).rstrip(".,;:!")
        said = [each for each in every if is_said(words, each)]
        alone = partial(_stands_alone, words, speech)
        if said and _is_statement(words, speech) and all(map(alone, said)):
            return words
    return ""


def _ended(speech: Speech, sentence: str) -> str:
    """The rule a sentence says is over; nothing where that is not certain."""
    words = sentence.split()
    bare = [loose(each) for each in words]
    verbs = [at for at, each in enumerate(bare) if each in speech.endings]
    unsure = has(sentence, speech.turners | speech.limits | speech.doubts)
    if len(verbs) != 1 or unsure or is_question(sentence):
        return ""
    first = verbs[0] + 1
    while first < len(words) and bare[first] in speech.articles:
        first += 1
    rule = " ".join(words[first:]).rstrip(".!")
    least, most = _RULE
    is_rule = any(each in speech.rules for each in bare[first:])
    is_whole = least <= len(rule) <= most and len(clauses(rule)) == 1
    return rule if is_rule and is_whole else ""


def struck_rule(slide: FamilySlide) -> str:
    """The rule the text says is no longer in force, to its last word."""
    ended = partial(_ended, speech_of(slide.language))
    return next(filter(None, map(ended, sentences(plain_text(slide.body)))), "")


__all__ = ["echo_word", "statement", "struck_rule"]
