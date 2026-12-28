"""The colours a person gives one item of a slide.

Gherkin: tests/features/item_colors_ae0763.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.application.services.carousel_template.item_colors import item_colors
from rag_backend.application.services.carousel_template.look_css import look_style
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models.slide_look import (
    PartColors,
    SlideLook,
    clean_look,
    look_of,
)
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

THEME = {"primary": "#8b5cf6", "accent": "#f59e0b", "background": "#0a0e17"}
RED, NAVY, CREAM = "#e11d2e", "#101040", "#f4efe6"
SECOND = "features[1]"


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _page(company: str | None, parts: dict[str, dict[str, str]] | None) -> str:
    project = new_project(company)
    project.status = "completed"
    deck = open_deck(CarouselSource(project, slide_rows(project), {}))
    slides = list(deck.current.slides)
    if parts is not None:
        slides[2] = replace(slides[2], look=clean_look({"parts": parts}))
    return Painter(deck, bootstrap_strategies()).final_page(slides, "pt")


def _rules(part: str, *, on_paper: bool = False, **colors: str) -> str:
    own = {part: PartColors.model_validate(colors)}
    return item_colors("#s", own, on_paper=on_paper)


# Scenario: One item in its own colour
def test_only_the_named_item_gets_the_colours() -> None:
    css = _rules(SECOND, accent=RED, boxes=NAVY)
    lines = css.splitlines()
    assert lines
    assert all(":nth-child(2)" in line for line in lines)
    assert f"background: {NAVY} !important;" in css
    assert ".feature-icon" in css
    assert f"color: {RED} !important;" in css
    assert f"--item-bg: {NAVY};" in css


# Scenario: One item in its own colour
def test_a_colour_for_the_icon_leaves_the_box_alone() -> None:
    assert "--item-bg" not in _rules(SECOND, accent=RED)
    assert "--accent" not in _rules(SECOND, boxes=RED)
    assert "border-color" not in _rules(SECOND, boxes=RED)


# Scenario: One item in its own colour
def test_it_wins_over_the_colours_of_the_slide() -> None:
    look = SlideLook.model_validate({
        "colors": {"accent": CREAM, "boxes": CREAM},
        "parts": {SECOND: {"accent": RED, "boxes": NAVY}},
    })
    css = look_style(3, look, THEME)
    assert css.index(CREAM) < css.index(RED)
    assert css.rindex(CREAM) < css.index(NAVY)
    assert look.recolors


# Scenario: One label or tick box of a company
def test_a_label_and_a_tick_box_are_coloured_alone() -> None:
    label = _rules(SECOND, on_paper=True, boxes=NAVY)
    assert label.startswith("#s .art > .label:nth-child(2) {")
    assert f"--boxes: {NAVY}; --on-boxes: #ffffff;" in label
    box = _rules("actions[0]", on_paper=True, accent=RED)
    assert box == f"#s .art .box:nth-of-type(3) {{ stroke: {RED}; }}\n"


# Scenario: One label or tick box of a company
def test_the_paper_page_carries_what_the_colour_needs() -> None:
    page = _page(TEST_COMPANY, {SECOND: {"boxes": NAVY}})
    assert page.count(" data-colored") >= 1
    assert "[data-colored] .label .paper" in page
    assert f"--boxes: {NAVY}" in page


# Scenario: A box under an added text
@pytest.mark.parametrize("on_paper", [False, True])
@pytest.mark.parametrize(("box", "ink"), [(NAVY, "#ffffff"), (CREAM, "#16181d")])
def test_an_added_text_gets_a_box(box: str, ink: str, *, on_paper: bool) -> None:
    css = _rules("added[0]", on_paper=on_paper, boxes=box)
    assert css.startswith('#s .added-item[data-added="0"] {')
    assert f"background: {box}; color: {ink}; padding:" in css
    icon = _rules("added[0]", on_paper=on_paper, accent=box)
    assert f"--accent: {box}; --goiaba-funda: {box};" in icon
    assert "background" not in icon


# Scenario: No item coloured
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_without_a_colour_nothing_changes(company: str | None) -> None:
    plain = _page(company, None)
    assert _page(company, {SECOND: {}}) == plain
    assert _rules("title", accent=RED) == ""
    assert _rules(SECOND) == ""
    assert clean_look({"parts": {SECOND: {}}}) is None
    look = look_of({"parts": {SECOND: {"accent": RED}, "features[0]": {}}})
    assert look is not None
    assert set(look.parts) == {SECOND}
