"""Ask the writer for other words in one place of a slide.

Nothing is stored: accepting a suggestion is an ordinary edit. A suggestion is offered
only when the slides have no problem with it that they did not have before. The same
text in the other language changes along, so that both go on saying the same.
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
    LANGUAGE_NAMES,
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
_TOO_LONG = "The whole {language} text gets {length} characters and may have {limit}."


@dataclass(frozen=True)
class RewordRequest:
    """What a person selected on a slide, and what they want of it.

    The texts of the ``fixed`` languages are published and take no change.
    """

    slide_index: int
    language: str
    path: str
    selection: Selection
    wish: Wish
    feedback: str = ""
    fixed: frozenset[str] = frozenset()


@dataclass(frozen=True)
class OtherLanguage:
    """The same text in the other language, as the writer is given it."""

    language: str
    text: str
    max_characters: int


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
    other: OtherLanguage | None = None


@dataclass(frozen=True)
class Written:
    """The new words, and the whole text in the other language when it changes too."""

    words: str
    other: str = ""


class Writer(Protocol):
    """Whoever finds other words."""

    async def write(self, task: WriterTask) -> Written:
        """The new words; empty when the answer holds none."""
        ...


class WriterUnavailableError(Exception):
    """No model answered."""


@dataclass(frozen=True)
class Suggestion:
    """The words before and after, and the whole text with the new ones.

    ``other`` is the same for the whole text in the other language, None when that one
    stays as it is.
    """

    language: str
    before: str
    after: str
    text: str
    other: Suggestion | None = None


@dataclass(frozen=True)
class Rewording:
    """One request on the slides as they are saved."""

    deck: EditorDeck
    slides: tuple[SlideWork, ...]
    request: RewordRequest
    piece: Piece
    other: Piece | None = None

    async def suggest(self, writer: Writer) -> Suggestion:
        """The first answer without a new problem, found in the time there is.

        When only the text in the other language has one, the rest is offered alone.
        """
        alone: list[Suggestion] = []
        try:
            async with asyncio.timeout(REWORD_TOTAL_SECONDS):
                found = await self._first_fit(writer, alone)
        except (TimeoutError, WriterUnavailableError) as exc:
            if not alone:
                raise WriterUnavailableError from exc
            found = None
        if found or alone:
            return found or alone[0]
        raise EditorRefusalError(CODE_NO_SUGGESTION, self.request.slide_index)

    async def _first_fit(
        self, writer: Writer, alone: list[Suggestion]
    ) -> Suggestion | None:
        """The first answer that fits; ``alone`` gets what fits in one language."""
        known = _kinds(slide_issues(self.deck, self.slides))
        problems: tuple[str, ...] = ()
        for _ in range(REWORD_ATTEMPTS):
            written = await writer.write(self._task(problems))
            words = self._fitted(written.words)
            if not shown(words).strip() or words == self.piece.typed:
                problems = (_SAME,)
                continue
            here = {self.request.language: self.piece.replaced(words)}
            there = self._there(written.other)
            problems = self._problems({**here, **there}, known)
            if not problems:
                return self._suggestion(words, {**here, **there})
            if there and not self._problems(here, known):
                alone.append(self._suggestion(words, here))
        return None

    def _limit(self, language: str) -> int | None:
        limits = text_limits(self.deck).get(self.request.slide_index, {})
        found = limits.get(language, {}).get(self.request.path)
        return found.max_characters if found else None

    def _slide(self, slides: tuple[SlideWork, ...]) -> SlideWork:
        return next(s for s in slides if s.index == self.request.slide_index)

    def _text(self, slides: tuple[SlideWork, ...], language: str) -> str:
        """The text the words are in, as it stands in ``slides``."""
        return self._slide(slides).texts[language][self.request.path]

    def _suggestion(self, words: str, texts: Mapping[str, str]) -> Suggestion:
        """What the person is offered when ``texts`` are saved."""
        slides, here = self._with(texts), self.request.language
        other = self.other
        there = None
        if other is not None and other.language in texts:
            text = self._text(slides, other.language)
            before = typed(self._text(self.slides, other.language))
            there = Suggestion(other.language, before, typed(text), text)
        text = self._text(slides, here)
        return Suggestion(here, self.piece.typed, words, text, there)

    def _task(self, problems: tuple[str, ...]) -> WriterTask:
        here = self.request.language
        own = self._slide(self.slides).texts[here]
        around = len(shown(self.piece.before + self.piece.after))
        length, limit = len(shown(self.piece.typed)), self._limit(here)
        room = length * 2 if limit is None else limit - around
        return WriterTask(
            words=self.piece.typed,
            whole_text=typed(self._text(self.slides, here)),
            slide={
                path: shown(text)
                for path, text in own.items()
                if text and path != self.request.path
            },
            request=self.request,
            max_characters=room if room > 0 else max(1, length - 1),
            has_bold=self.piece.mixes_weights,
            problems=problems,
            other=self._other_language(),
        )

    def _other_language(self) -> OtherLanguage | None:
        """The other text, which may be as long as it is when it is too long already."""
        if self.other is None:
            return None
        language, length = self.other.language, len(shown(self.other.typed))
        limit = self._limit(language)
        longest = length * 2 if limit is None else max(limit, length)
        whole = typed(self._text(self.slides, language))
        return OtherLanguage(language, whole, longest)

    def _fitted(self, answer: str) -> str:
        """The answer as it can stand in the text."""
        words = sanitize_edited_copy(" ".join(answer.split()))
        if not pairs_marks(words):
            return ""
        words = typed(words) if self.piece.mixes_weights else shown(words)
        if not shown(self.piece.typed).endswith(_FULL_STOP):
            words = words.removesuffix(_FULL_STOP)
        return words

    def _there(self, answer: str) -> dict[str, str]:
        """The other language's text with its change; empty when it stays as it is."""
        text = "\n".join(" ".join(line.split()) for line in answer.strip().splitlines())
        if self.other is None or not shown(text).strip() or not pairs_marks(text):
            return {}
        language, changed = self.other.language, self.other.replaced(text)
        same = changed == self._text(self.slides, language)
        return {} if same else {language: changed}

    def _problems(
        self, texts: Mapping[str, str], known: Counter[tuple[object, ...]]
    ) -> tuple[str, ...]:
        """What is wrong with the slides now and was not before."""
        slides = self._with(texts)
        found = [i.message for i in _new(slide_issues(self.deck, slides), known)]
        for language in texts:
            found.extend(self._length_problems(slides, language))
        return tuple(dict.fromkeys(found))

    def _length_problems(
        self, slides: tuple[SlideWork, ...], language: str
    ) -> list[str]:
        """A text that is too long may stay so while it gets shorter."""
        before = len(shown(self._text(self.slides, language)))
        after, limit = len(shown(self._text(slides, language))), self._limit(language)
        found = []
        is_asked = language == self.request.language
        if is_asked and self.request.wish is Wish.SHORTER and after >= before:
            found.append(_NOT_SHORTER)
        if limit is not None and after > limit and after >= before:
            name = LANGUAGE_NAMES[language]
            found.append(_TOO_LONG.format(language=name, length=after, limit=limit))
        return found

    def _with(self, texts: Mapping[str, str]) -> tuple[SlideWork, ...]:
        """The slides as they would be saved with ``texts``."""
        request = self.request
        changed = {language: {request.path: text} for language, text in texts.items()}
        sizes = self._slide(self.slides).sizes
        return accept(self.slides, [SlideWork(request.slide_index, changed, sizes)])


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


def _in_other_language(
    deck: EditorDeck, slide: SlideWork, request: RewordRequest
) -> Piece | None:
    """The same text in the language that has to say the same; None without one."""
    for language in deck.languages:
        text = slide.texts.get(language, {}).get(request.path) or ""
        closed = language == request.language or language in request.fixed
        if not closed and shown(text).strip():
            return selected_piece(text, Selection(0, len(text), text), language)
    return None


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
    other = _in_other_language(deck, slide, request)
    return Rewording(deck, slides, request, piece, other)


__all__ = [
    "OtherLanguage",
    "RewordRequest",
    "Rewording",
    "Suggestion",
    "Writer",
    "WriterTask",
    "WriterUnavailableError",
    "Written",
    "start_rewording",
]
