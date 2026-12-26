"""A piece of a slide's text, and other words in its place.

Bold is written as ``**`` or ``<strong>``. The text outside the piece is never written
again, so it stays as it is to the letter, bold marks included.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from rag_backend.modules.slide_editor.constants import (
    CODE_NO_WORDS,
    CODE_WORDS_CHANGED,
)
from rag_backend.modules.slide_editor.domain.models import EditorRefusalError

_ASTERISKS = "**"
_TAGS = ("<strong>", "</strong>")
_MARK = re.compile(r"\*\*|</?strong>", re.IGNORECASE)
_LEADING = re.compile(r"(?:\s|\*\*|</?strong>)+", re.IGNORECASE)
_TRAILING = re.compile(r"(?:\s|\*\*|</?strong>)+\Z", re.IGNORECASE)
_LANGUAGE_WITH_TAGS = "en"


@dataclass(frozen=True)
class Selection:
    """Words of a stored text, by the characters they start and end at."""

    start: int
    end: int
    words: str


@dataclass(frozen=True)
class _Run:
    """Characters of one weight."""

    text: str
    bold: bool


def _after(mark: str, *, bold: bool) -> bool:
    """The weight that follows ``mark``."""
    return not bold if mark == _ASTERISKS else not mark.startswith("</")


def _runs(text: str, *, bold: bool = False) -> Iterator[_Run]:
    """The characters of ``text`` without its marks."""
    place = 0
    for mark in _MARK.finditer(text):
        if mark.start() > place:
            yield _Run(text[place : mark.start()], bold)
        bold, place = _after(mark.group(), bold=bold), mark.end()
    if place < len(text):
        yield _Run(text[place:], bold)


def _weight_at(text: str, place: int) -> bool:
    """Whether what follows ``place`` is bold."""
    bold = False
    for mark in _MARK.finditer(text, 0, place):
        bold = _after(mark.group(), bold=bold)
    return bold


def _typed(runs: Sequence[_Run]) -> str:
    """The runs as a person types them, bold between asterisks."""
    return "".join(
        f"{_ASTERISKS}{run.text}{_ASTERISKS}" if run.bold else run.text for run in runs
    )


def shown(text: str) -> str:
    """The text without its bold marks."""
    return "".join(run.text for run in _runs(text))


def typed(text: str) -> str:
    """The text with asterisks around what is bold."""
    return _typed(tuple(_runs(text)))


def pairs_marks(text: str) -> bool:
    """Whether every bold mark of ``text`` has its other one."""
    return not (len(_MARK.findall(text)) % 2 or _weight_at(text, len(text)))


@dataclass(frozen=True)
class Piece:
    """The selected words, between the text before and after them."""

    before: str
    words: str
    after: str
    language: str

    @property
    def _bold(self) -> tuple[bool, bool]:
        """The weight at the first character, and where the text goes on."""
        start = _weight_at(self.before, len(self.before))
        return start, _weight_at(
            self.before + self.words, len(self.before) + len(self.words)
        )

    @property
    def runs(self) -> tuple[_Run, ...]:
        """The words by weight."""
        return tuple(_runs(self.words, bold=self._bold[0]))

    @property
    def mixes_weights(self) -> bool:
        """Whether only a part of the words is bold."""
        return len({run.bold for run in self.runs}) > 1

    @property
    def typed(self) -> str:
        """The words as shown to a person; one weight needs no marks."""
        return (
            _typed(self.runs)
            if self.mixes_weights
            else "".join(run.text for run in self.runs)
        )

    def _marks(self) -> tuple[str, str]:
        whole = f"{self.before}{self.words}{self.after}".lower()
        tags = _TAGS[0] in whole
        if tags or (_ASTERISKS not in whole and self.language == _LANGUAGE_WITH_TAGS):
            return _TAGS
        return _ASTERISKS, _ASTERISKS

    def replaced(self, words: str) -> str:
        """The whole text with ``words`` in place of the piece."""
        runs = tuple(_runs(words))
        if not self.mixes_weights:
            runs = (_Run("".join(run.text for run in runs), self.runs[0].bold),)
        weight, end = self._bold
        opening, closing = self._marks()
        parts = []
        for run in (*runs, _Run("", end)):
            if run.bold != weight:
                parts.append(opening if run.bold else closing)
            parts.append(run.text)
            weight = run.bold
        return self._joined("".join(parts), (opening, closing))

    def _joined(self, words: str, marks: tuple[str, str]) -> str:
        """The whole text; a pair of marks left with nothing in it goes."""
        opening, closing = marks
        start, end = self._bold
        before, after = self.before, self.after
        if start and before.endswith(opening) and words.startswith(closing):
            before, words = before.removesuffix(opening), words.removeprefix(closing)
        if end and words.endswith(opening) and after.startswith(closing):
            words, after = words.removesuffix(opening), after.removeprefix(closing)
        return f"{before}{words}{after}"


def _outside_marks(text: str, selection: Selection) -> tuple[int, int]:
    """The place of the words, without half a mark or the marks and spaces around."""
    start, end = selection.start, selection.end
    for mark in _MARK.finditer(text):
        if mark.start() < start < mark.end():
            start = mark.end()
        if mark.start() < end < mark.end():
            end = mark.start()
    leading = _LEADING.match(text, start, max(start, end))
    start = leading.end() if leading else start
    trailing = _TRAILING.search(text, start, max(start, end))
    return start, trailing.start() if trailing else end


def selected_piece(text: str, selection: Selection, language: str) -> Piece:
    """The selected words of ``text``; refused when they are no longer there."""
    start, end = selection.start, selection.end
    if end > len(text) or text[start:end] != selection.words:
        raise EditorRefusalError(CODE_WORDS_CHANGED)
    start, end = _outside_marks(text, selection)
    if start >= end:
        raise EditorRefusalError(CODE_NO_WORDS)
    return Piece(text[:start], text[start:end], text[end:], language)


__all__ = ["Piece", "Selection", "pairs_marks", "selected_piece", "shown", "typed"]
