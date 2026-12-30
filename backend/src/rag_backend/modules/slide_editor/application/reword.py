"""Ask the writer for other words in one place of a slide.

Nothing is stored: accepting a suggestion is an ordinary edit. A suggestion is offered
only when the slides have no problem with it that they did not have before.
"""

from __future__ import annotations

import asyncio
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from rag_backend.domain.copy_sanitize import sanitize_edited_copy
from rag_backend.modules.slide_editor.application.checks import (
    slide_issues,
    text_limits,
)
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.labels import (
    is_label,
)
from rag_backend.modules.slide_editor.application.work import accept
from rag_backend.modules.slide_editor.constants import (
    CODE_NO_SUGGESTION,
    CODE_SLIDE_LOCKED,
    CODE_UNKNOWN_TEXT,
    REWORD_ATTEMPTS,
    REWORD_TOTAL_SECONDS,
    Wish,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    SlideIssue,
    SlideWork,
)
from rag_backend.modules.slide_editor.domain.selection import (
    Piece,
    Selection,
    pairs_marks,
    selected_piece,
    shown,
    typed,
)

_FULL_STOP = "."
_MEASURED = re.compile(r"\(got \d+\)")
_SAME = "The answer is empty, has unpaired bold marks or repeats the selected words."
_NOT_SHORTER = "The answer is not shorter than the selected words."
_TOO_LONG = "The whole text gets {length} characters and may have {limit}."


@dataclass(frozen=True)
class RewordRequest:
    """What a person selected on a slide, and what they want of it."""

    slide_index: int
    language: str
    path: str
    selection: Selection
    wish: Wish
    feedback: str = ""


@dataclass(frozen=True)
class WriterTask:
    """What the writer is given; ``problems`` is why earlier answers were refused."""

    words: str
    whole_text: str
    slide: Mapping[str, str]
    request: RewordRequest
    max_characters: int
    has_bold: bool
    problems: tuple[str, ...] = ()


class Writer(Protocol):
    """Whoever finds other words."""

    async def write(self, task: WriterTask) -> str:
        """The new words; empty when the answer holds none."""
        ...


class WriterUnavailableError(Exception):
    """No model answered."""


@dataclass(frozen=True)
class Suggestion:
    """The words before and after, and the whole text with the new ones."""

    before: str
    after: str
    text: str


@dataclass(frozen=True)
class Rewording:
    """One request on the slides as they are saved."""

    deck: EditorDeck
    slides: tuple[SlideWork, ...]
    request: RewordRequest
    piece: Piece

    async def suggest(self, writer: Writer) -> Suggestion:
        """The first answer without a new problem, found in the time there is."""
        try:
            async with asyncio.timeout(REWORD_TOTAL_SECONDS):
                return await self._first_fit(writer)
        except TimeoutError as exc:
            raise WriterUnavailableError from exc

    async def _first_fit(self, writer: Writer) -> Suggestion:
        known = _kinds(slide_issues(self.deck, self.slides))
        problems: tuple[str, ...] = ()
        for _ in range(REWORD_ATTEMPTS):
            words = self._fitted(await writer.write(self._task(problems)))
            if not shown(words).strip() or words == self.piece.typed:
                problems = (_SAME,)
                continue
            slides = self._with(self.piece.replaced(words))
            problems = self._problems(words, slides, known)
            if not problems:
                return Suggestion(self.piece.typed, words, self._text(slides))
        raise EditorRefusalError(CODE_NO_SUGGESTION, self.request.slide_index)

    @property
    def _limit(self) -> int | None:
        limits = text_limits(self.deck).get(self.request.slide_index, {})
        found = limits.get(self.request.language, {}).get(self.request.path)
        return found.max_characters if found else None

    def _slide(self, slides: tuple[SlideWork, ...]) -> SlideWork:
        return next(s for s in slides if s.index == self.request.slide_index)

    def _text(self, slides: tuple[SlideWork, ...]) -> str:
        """The text the words are in, as it stands in ``slides``."""
        own = self._slide(slides).texts[self.request.language]
        return own[self.request.path]

    def _task(self, problems: tuple[str, ...]) -> WriterTask:
        own = self._slide(self.slides).texts[self.request.language]
        around = len(shown(self.piece.before + self.piece.after))
        length = len(shown(self.piece.typed))
        room = length * 2 if self._limit is None else self._limit - around
        return WriterTask(
            words=self.piece.typed,
            whole_text=typed(self._text(self.slides)),
            slide={
                path: shown(text)
                for path, text in own.items()
                if text and path != self.request.path
            },
            request=self.request,
            max_characters=room if room > 0 else max(1, length - 1),
            has_bold=self.piece.mixes_weights,
            problems=problems,
        )

    def _fitted(self, answer: str) -> str:
        """The answer as it can stand in the text."""
        words = sanitize_edited_copy(" ".join(answer.split()))
        if not pairs_marks(words):
            return ""
        words = typed(words) if self.piece.mixes_weights else shown(words)
        if not shown(self.piece.typed).endswith(_FULL_STOP):
            words = words.removesuffix(_FULL_STOP)
        return words

    def _problems(
        self,
        words: str,
        slides: tuple[SlideWork, ...],
        known: Counter[tuple[object, ...]],
    ) -> tuple[str, ...]:
        """What is wrong with the slides now and was not before."""
        found = [i.message for i in _new(slide_issues(self.deck, slides), known)]
        before, after = len(shown(self.piece.typed)), len(shown(words))
        if self.request.wish is Wish.SHORTER and after >= before:
            found.append(_NOT_SHORTER)
        length, limit = len(shown(self._text(slides))), self._limit
        if limit is not None and length > limit and after >= before:
            found.append(_TOO_LONG.format(length=length, limit=limit))
        return tuple(dict.fromkeys(found))

    def _with(self, text: str) -> tuple[SlideWork, ...]:
        """The slides as they would be saved with ``text``."""
        request = self.request
        texts = {request.language: {request.path: text}}
        sizes = self._slide(self.slides).sizes
        return accept(self.slides, [SlideWork(request.slide_index, texts, sizes)])


def _kind(issue: SlideIssue) -> tuple[object, ...]:
    """What the issue is about and says, without how long the text is now."""
    message = _MEASURED.sub("", issue.message)
    return issue.code, issue.slide_index, issue.locale, issue.field, message


def _kinds(issues: Sequence[SlideIssue]) -> Counter[tuple[object, ...]]:
    return Counter(_kind(issue) for issue in issues)


def _new(
    issues: Sequence[SlideIssue], known: Counter[tuple[object, ...]]
) -> list[SlideIssue]:
    added = _kinds(issues) - known
    return [issue for issue in issues if _kind(issue) in added]


def start_rewording(
    deck: EditorDeck, slides: tuple[SlideWork, ...], request: RewordRequest
) -> Rewording:
    """Find the selected words; refused on an approved slide or when they moved.

    The slides of a finished carousel all count as approved and can still be edited.
    """
    index = request.slide_index
    slide = next((each for each in slides if each.index == index), None)
    if slide is None:
        raise EditorRefusalError(CODE_UNKNOWN_TEXT, index)
    text = slide.texts.get(request.language, {}).get(request.path)
    if text is None or is_label(request.path):
        raise EditorRefusalError(CODE_UNKNOWN_TEXT, index)
    if slide.approved and not deck.finished:
        raise EditorRefusalError(CODE_SLIDE_LOCKED, index)
    piece = selected_piece(text, request.selection, request.language)
    return Rewording(deck, slides, request, piece)


__all__ = [
    "RewordRequest",
    "Rewording",
    "Suggestion",
    "Writer",
    "WriterTask",
    "WriterUnavailableError",
    "start_rewording",
]
