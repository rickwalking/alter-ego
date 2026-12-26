"""Other words in the place of a selection, with bold around or in it.

Gherkin: tests/features/slide_reword_ae0709.feature
"""

from __future__ import annotations

from typing import NamedTuple

import pytest

from rag_backend.modules.slide_editor.domain.selection import (
    Selection,
    pairs_marks,
    selected_piece,
    shown,
    typed,
)
from rag_backend.modules.slide_editor.public import EditorRefusalError

pytestmark = pytest.mark.unit

_PT = "Um **fato** curto."
_EN = "A <strong>short</strong> fact."


class Case(NamedTuple):
    """Words selected in a text, and the text once they are replaced."""

    text: str
    language: str
    words: str
    shown_as: str
    answer: str
    expected: str


def _select(text: str, words: str) -> Selection:
    start = text.index(words)
    return Selection(start, start + len(words), words)


# Scenario: Bold words
@pytest.mark.parametrize(
    "case",
    [
        Case(_PT, "pt", "fato", "fato", "dado", "Um **dado** curto."),
        Case(_PT, "pt", "Um **fato", "Um **fato**", "a b", "a b curto."),
        Case(_PT, "pt", "**fato**", "fato", "dado", "Um **dado** curto."),
        Case(_PT, "pt", "fato**", "fato", "dado", "Um **dado** curto."),
        Case(_PT, "pt", "*fato*", "fato", "dado", "Um **dado** curto."),
        Case(_PT, "pt", "Um *", "Um", "Outro", "Outro **fato** curto."),
        Case(_PT, "pt", " curto", "curto", "**novo**", "Um **fato** novo."),
        Case(_PT, "pt", "fato** curto", "**fato** curto", "**a** b", "Um **a** b."),
        Case(_PT, "pt", "fato** curto", "**fato** curto", "a b", "Um a b."),
        Case(
            _PT, "pt", "Um **fa", "Um **fa**", "Certo **da**", "Certo **dato** curto."
        ),
        Case(
            _PT, "pt", _PT, "Um **fato** curto.", "Eis **um** dado.", "Eis **um** dado."
        ),
        Case(_EN, "en", "short", "short", "new", "A <strong>new</strong> fact."),
        Case(
            _EN,
            "en",
            "short</strong> fact",
            "**short** fact",
            "**new** thing",
            "A <strong>new</strong> thing.",
        ),
        Case("Fato 😀 curto", "pt", "curto", "curto", "novo", "Fato 😀 novo"),
    ],
)
def test_words_around_the_selection_stay(case: Case) -> None:
    piece = selected_piece(case.text, _select(case.text, case.words), case.language)
    assert piece.typed == case.shown_as
    assert piece.replaced(case.answer) == case.expected


# Scenario: The text changed meanwhile
@pytest.mark.parametrize(
    "selection", [Selection(0, 4, "Dois"), Selection(3, 99, _PT[3:])]
)
def test_words_that_moved_are_refused(selection: Selection) -> None:
    with pytest.raises(EditorRefusalError, match="words_changed"):
        selected_piece(_PT, selection, "pt")


@pytest.mark.parametrize("words", ["", " ", "**", "** "])
def test_a_selection_without_words_is_refused(words: str) -> None:
    with pytest.raises(EditorRefusalError, match="no_words_selected"):
        selected_piece(_PT, _select(_PT, words), "pt")


def test_texts_are_read_with_and_without_marks() -> None:
    assert shown(_EN) == "A short fact."
    assert typed(_EN) == "A **short** fact."
    assert pairs_marks(_PT)
    assert not pairs_marks("um **só")
    assert not pairs_marks("</strong>um<strong>")
