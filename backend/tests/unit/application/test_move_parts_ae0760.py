"""The parts a person moved, as they are kept and drawn.

Gherkin: tests/features/move_parts_ae0760.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.application.services.carousel_template.moved_parts import (
    paper_moves,
    picture_moves,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models.slide_look import Move, clean_look
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

FAR = Move(x=40, y=-300)
Moves = dict[str, dict[str, int]]


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None = None) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    return open_deck(CarouselSource(project, slide_rows(project), {}))


def _page(deck: EditorDeck, moves: Moves | None = None, language: str = "pt") -> str:
    slides = list(deck.current.slides)
    if moves is not None:
        slides[2] = replace(slides[2], look=clean_look({"moves": moves}))
    return Painter(deck, bootstrap_strategies()).final_page(slides, language)


# Scenario: A moved text in the files
@pytest.mark.parametrize("language", ["pt", "en"])
def test_a_moved_text_is_that_far_from_its_place(language: str) -> None:
    page = _page(_deck(), {"heading": {"x": 40, "y": -300}}, language)
    assert "translate: calc(40 * var(--px)) calc(-300 * var(--px))" in page
    assert page.count("<style data-moves>") == 1
    assert "<slide-text style=\"--moved:'heading'\">" in page
    assert "overflow: visible !important" in page


# Scenario: A moved text in the files
def test_each_part_of_the_picture_template_has_its_element() -> None:
    rules = picture_moves(
        "S", {"features[1]": FAR, "stats[0]": FAR, "label": FAR, "body": FAR}
    )
    assert ".pov-check-item):nth-child(2) {" in rules
    assert "S .stat-card:nth-child(1) {" in rules
    assert "S .look-label {" in rules
    assert "S :has(> slide-text[style*=\"--moved:'body'\"]) {" in rules


# Scenario: The company template
def test_the_label_or_box_of_a_point_goes_along() -> None:
    rules = paper_moves("S", {"features[1]": FAR, "drawing": FAR, "body": FAR})
    assert (
        "S .points > li:nth-child(2) { transform: translate(40px, -300px); }" in rules
    )
    assert "S .art > .label:nth-child(2), S .art .box:nth-of-type(4) {" in rules
    assert "S [data-art] { translate: 40px -300px; }" in rules
    page = _page(_deck(TEST_COMPANY), {"heading": {"x": 1, "y": 2}})
    assert '[data-etiqueta-slide="3"] .copy > :has(' in page


# Scenario: Nothing moved
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_a_deck_nobody_moved_is_drawn_as_before(company: str | None) -> None:
    deck = _deck(company)
    plain = _page(deck)
    assert "data-moves" not in plain
    assert _page(deck, {"heading": {"x": 0, "y": 0}}) == plain


# Scenario: Nothing moved
@pytest.mark.parametrize(
    "moves",
    [
        {"heading": {"x": 0, "y": 0}},
        {"heading": {"x": 1081, "y": 0}},
        {"features[1].title": {"x": 1, "y": 0}},
        {"a'] {": {"x": 1, "y": 0}},
    ],
)
def test_a_move_that_changes_nothing_or_cannot_be_is_not_kept(moves: Moves) -> None:
    assert clean_look({"moves": moves}) is None
