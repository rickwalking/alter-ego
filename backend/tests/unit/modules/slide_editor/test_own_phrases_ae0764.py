"""Which new texts of a carousel are named for a banned phrase.

Gherkin: tests/features/own_banned_phrases_ae0764.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.domain.slop_copy import phrases_in
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    SlideIssue,
    SlideWork,
    banned_in_own_words,
    open_deck,
)
from tests.support.claim_rules import insurer_state
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

BANNED = ["jornada", "game changer", "jornada"]
SAID = "A jornada, um game changer"


def _deck(state: dict[str, object] | None = None) -> EditorDeck:
    project = new_project(None)
    project.status = "completed"
    return open_deck(CarouselSource(project, slide_rows(project), state or {}))


def _said(slide: SlideWork, language: str, path: str) -> SlideWork:
    own = {**slide.texts[language], path: SAID}
    return replace(slide, texts={**slide.texts, language: own})


# Scenario: Named wherever it is written
def test_a_new_text_is_named_with_its_place() -> None:
    deck = _deck()
    first, second, *others = deck.current.slides
    slides = [first, _said(second, "en", "heading"), *others]
    assert banned_in_own_words(deck, slides, BANNED) == (
        SlideIssue(
            code="own_banned_phrase",
            message="On your list of banned phrases: jornada; game changer",
            slide_index=second.index,
            locale="en",
            field="heading",
            blocking=False,
        ),
    )
    assert banned_in_own_words(deck, slides, ()) == ()


# Scenario: A text nobody changed
def test_a_text_the_carousel_had_is_not_named() -> None:
    written = _deck()
    first, *others = written.current.slides
    deck = _deck()
    deck.__dict__["current"] = replace(
        written.current, slides=(_said(first, "pt", "heading"), *others)
    )
    assert banned_in_own_words(deck, deck.current.slides, BANNED) == ()
    moved = _said(first, "pt", "body")
    assert banned_in_own_words(deck, [moved, *others], BANNED) == ()
    elsewhere = [first, _said(others[0], "pt", "heading"), *others[1:]]
    found = banned_in_own_words(deck, elsewhere, BANNED)
    assert [each.slide_index for each in found] == [others[0].index]


# Scenario: A company studio
def test_a_deck_with_claim_rules_is_left_to_them() -> None:
    deck = _deck(insurer_state())
    slides = [_said(each, "pt", "heading") for each in deck.current.slides]
    assert banned_in_own_words(deck, slides, BANNED) == ()


# Scenario: Written another way
# Scenario: Part of a longer word
@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("DIVISOR DE AGUAS", ["divisor de águas"]),
        ("um <strong>divisor</strong> de águas", ["divisor de águas"]),
        ("divisor de aguaceiros", []),
        ("nada disso", []),
    ],
)
def test_whole_words_without_case_accents_or_marks(text: str, found: list[str]) -> None:
    assert phrases_in(text, ["divisor de águas", " "]) == found
