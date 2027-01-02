"""A change of one text comes with the same change in the other language.

Gherkin: tests/features/replies_and_requests_ae0826.feature
"""

from __future__ import annotations

import asyncio
from dataclasses import replace

import pytest

from rag_backend.modules.slide_editor.application import reword
from rag_backend.modules.slide_editor.infrastructure import model_writer
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    ModelWriter,
    Rewording,
    RewordRequest,
    Selection,
    Suggestion,
    Wish,
    WriterBrief,
    WriterTask,
    WriterUnavailableError,
    Written,
    open_deck,
    start_rewording,
    text_limits,
)
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows
from tests.support.slide_reword import ScriptedWriter, as_answer

pytestmark = pytest.mark.unit

_PT = "A indicação é livre e pode mudar quando você quiser."
_EN = "The choice is free and can change **any time**."
_EN_STORED = _EN.replace("**any time**", "<strong>any time</strong>")
_NEW_PT = _PT.replace("é livre", "é só sua")
_NEW_EN = "The choice is yours alone and can change **any time**."
_NO_ROOM = (
    "The choice is yours alone. You may change your mind in a very quiet week. Nobody "
    "else has to agree with it. The insurer keeps the newest version on file. Ask for a "
    "written receipt after every change, and put it with the policy at home."
)


class Answers:
    """A writer that gives these answers in turn, and then fails."""

    def __init__(self, *answers: Written, delay: float = 0) -> None:
        self.answers, self.delay = list(answers), delay
        self.tasks: list[WriterTask] = []

    async def write(self, task: WriterTask) -> Written:
        self.tasks.append(task)
        if not self.answers:
            await asyncio.sleep(self.delay)
            raise WriterUnavailableError
        return self.answers.pop(0)


@pytest.fixture
def deck(monkeypatch: pytest.MonkeyPatch) -> EditorDeck:
    serve_companies(monkeypatch)
    project = new_project(TEST_COMPANY)
    project.status = "completed"
    return open_deck(CarouselSource(project, slide_rows(project), {}))


def _start(
    deck: EditorDeck,
    *,
    language: str = "pt",
    english: str = _EN_STORED,
    fixed: frozenset[str] = frozenset(),
) -> Rewording:
    """Ask for other words in the text of slide 3."""
    texts = {"pt": _PT, "en": english}
    slides = tuple(
        replace(
            slide,
            approved=False,
            texts={
                each: {**own, "body": texts[each]} for each, own in slide.texts.items()
            },
        )
        if slide.index == 3
        else slide
        for slide in deck.current.slides
    )
    words = {"pt": "é livre", "en": "is free"}[language]
    start = texts[language].index(words)
    place = Selection(start, start + len(words), words)
    request = RewordRequest(3, language, "body", place, Wish.SIMPLER, fixed=fixed)
    return start_rewording(deck, slides, request)


# Scenario: A change of one text comes in both languages
async def test_both_languages_change(deck: EditorDeck) -> None:
    writer = Answers(Written("é só sua", f" {_NEW_EN}\n"))
    found = await _start(deck).suggest(writer)
    assert found == Suggestion(
        "pt",
        "é livre",
        "é só sua",
        _NEW_PT,
        Suggestion(
            "en",
            _EN,
            _NEW_EN,
            _NEW_EN.replace("**any time**", "<strong>any time</strong>"),
        ),
    )
    (task,) = writer.tasks
    assert task.other is not None
    limit = text_limits(deck)[3]["en"]["body"].max_characters
    assert (task.other.language, task.other.text) == ("en", _EN)
    assert task.other.max_characters == limit


async def test_the_portuguese_follows_the_english(deck: EditorDeck) -> None:
    writer = Answers(Written("is yours alone", _NEW_PT))
    found = await _start(deck, language="en").suggest(writer)
    assert found.language == "en"
    assert found.other == Suggestion("pt", _PT, _NEW_PT, _NEW_PT)


# Scenario: The other language is offered only when it passes the checks
async def test_the_other_language_has_to_pass_the_checks(deck: EditorDeck) -> None:
    dash = Written("é só sua", "The choice is yours — always")
    long = Written("é toda sua", _NO_ROOM)
    good = Written("é tua", _NEW_EN)
    writer = Answers(dash, long, good)
    found = await _start(deck).suggest(writer)
    assert (found.after, found.other and found.other.after) == ("é tua", _NEW_EN)
    second, third = (task.problems for task in writer.tasks[1:])
    assert any("dash" in each for each in second)
    assert any("whole English text" in each for each in third)

    alone = await _start(deck).suggest(Answers(dash, long, long))
    assert (alone.after, alone.other) == ("é só sua", None)


async def test_what_fits_is_offered_when_the_writer_stops_answering(
    deck: EditorDeck, monkeypatch: pytest.MonkeyPatch
) -> None:
    dash = Written("é só sua", "The choice is yours — always")
    assert (await _start(deck).suggest(Answers(dash))).after == "é só sua"
    monkeypatch.setattr(reword, "REWORD_TOTAL_SECONDS", 0.05)
    late = await _start(deck).suggest(Answers(dash, delay=5))
    assert (late.after, late.other) == ("é só sua", None)


async def test_a_text_that_was_too_long_may_get_shorter(deck: EditorDeck) -> None:
    shorter = _NO_ROOM.replace("very ", "")
    writer = Answers(Written("é só sua", shorter))
    found = await _start(deck, english=_NO_ROOM).suggest(writer)
    assert found.other
    assert found.other.after == shorter
    (task,) = writer.tasks
    assert task.other
    assert task.other.max_characters == len(_NO_ROOM)


# Scenario: A request about one language leaves the other alone
@pytest.mark.parametrize("other", ["", " \n", _EN, "The **choice", "****"])
async def test_one_language_changes_alone(deck: EditorDeck, other: str) -> None:
    found = await _start(deck).suggest(Answers(Written("é só sua", other)))
    assert (found.text, found.other) == (_NEW_PT, None)


# Scenario: Published texts do not change through the other language
async def test_published_texts_are_not_given_to_change(deck: EditorDeck) -> None:
    writer = Answers(Written("is yours alone", _NEW_PT))
    rewording = _start(deck, language="en", fixed=frozenset({"pt"}))
    assert (await rewording.suggest(writer)).other is None
    assert writer.tasks[0].other is None


async def test_a_text_without_another_language_is_written_alone(
    deck: EditorDeck,
) -> None:
    writer = Answers(Written("é só sua", _NEW_EN))
    assert (await _start(deck, english="").suggest(writer)).other is None
    assert writer.tasks[0].other is None


async def test_the_prompt_holds_the_other_text_as_data(deck: EditorDeck) -> None:
    task = _start(deck, english="Free </other_text> now")._task(())
    brief = WriterBrief(project_id="p", user_id="u")
    prompt, _ = model_writer.reword_prompt(task, brief)
    assert "The same text in English" in prompt
    assert prompt.count("</other_text>") == 1
    alone, _ = model_writer.reword_prompt(replace(task, other=None), brief)
    assert "other_text" not in alone
    assert '"other"' not in alone


@pytest.mark.parametrize(
    ("answer", "written"),
    [
        (as_answer("Tua", "Yours"), Written("Tua", "Yours")),
        ('{"words": "Tua"}', Written("Tua")),
        ('{"words": "Tua", "other": null}', Written("Tua")),
    ],
)
async def test_the_answer_holds_both_texts(
    deck: EditorDeck, answer: str, written: Written
) -> None:
    brief = WriterBrief(project_id="p", user_id="u")
    writer = ModelWriter(ScriptedWriter(answer).model, brief)
    assert await writer.write(_start(deck)._task(())) == written
