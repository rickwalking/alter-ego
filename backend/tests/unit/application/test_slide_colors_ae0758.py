"""The colours a person gives the parts of a slide, as they are kept and drawn.

Gherkin: tests/features/slide_colors_ae0758.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.application.services.carousel_template.look_css import look_style
from rag_backend.application.services.carousel_template.slide_colors import (
    paper_names,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models.slide_look import (
    Colors,
    SlideLook,
    clean_look,
    look_of,
)
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

THEME = {"primary": "#8b5cf6", "accent": "#f59e0b", "background": "#0a0e17"}
RED, NAVY, CREAM = "#e11d2e", "#101040", "#f4efe6"


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None = None) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    return open_deck(CarouselSource(project, slide_rows(project), {}))


def _page(deck: EditorDeck, colors: dict[str, str | None] | None = None) -> str:
    slides = list(deck.current.slides)
    if colors is not None:
        slides[2] = replace(slides[2], look=clean_look({"colors": colors}))
    return Painter(deck, bootstrap_strategies()).final_page(slides, "pt")


def _style(**colors: str) -> str:
    return look_style(3, SlideLook(colors=Colors.model_validate(colors)), THEME)


# Scenario: The parts of a slide in a chosen colour
def test_each_part_has_its_own_colour() -> None:
    text = _style(text=RED)
    assert f"--text: {RED};" in text
    assert f"color: {RED};" in text
    assert "--accent" not in text
    accent = _style(accent=RED)
    for name in ("--accent", "--title-accent", "--primary", "--number"):
        assert f"{name}: {RED};" in accent
    assert "--text:" not in accent
    assert ".feature-icon" in accent
    assert f"background: {RED} !important; color: #ffffff !important;" in accent
    boxes = _style(boxes=RED)
    assert f"--item-bg: {RED};" in boxes
    assert ".feature-item" in boxes
    assert "border-color" not in boxes


# Scenario: The parts of a slide in a chosen colour
def test_only_the_coloured_slide_changes() -> None:
    page = _page(_deck(), {"accent": RED})
    assert page.count('data-look="3"><') <= 1
    assert 'data-look="2"' not in page


# Scenario: The parts of a slide in a chosen colour
def test_a_chosen_colour_wins_over_the_one_for_a_background() -> None:
    look = SlideLook.model_validate({
        "backdrop": {"source": "flat", "color": CREAM},
        "colors": {"text": RED},
    })
    css = look_style(3, look, THEME)
    assert css.rindex(f"--text: {RED};") > css.index("--text: #")


# Scenario: A slide of a company
def test_a_company_slide_has_the_colours() -> None:
    page = _page(
        _deck(TEST_COMPANY),
        {"ground": NAVY, "text": CREAM, "accent": RED, "boxes": CREAM},
    )
    assert page.count(" data-colored style=") == 1
    for rule in (f"--ground:{NAVY}", f"--ink:{CREAM}", f"--boxes:{CREAM}"):
        assert rule in page


# Scenario: A slide of a company
@pytest.mark.parametrize(("paper", "ink"), [(NAVY, "#ffffff"), (CREAM, "#16181d")])
def test_what_is_written_on_a_label_can_be_read(paper: str, ink: str) -> None:
    assert paper_names(Colors(boxes=paper))["--on-boxes"] == ink


# Scenario: No colour chosen
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_a_page_without_colours_stays_as_it_was(company: str | None) -> None:
    deck = _deck(company)
    plain = _page(deck)
    nothing = dict.fromkeys(("text", "accent", "boxes", "ground"))
    assert clean_look({"colors": nothing}) is None
    assert _page(deck, nothing) == plain
    assert "data-colored" not in plain


# Scenario: A colour that hides a text
def test_a_coloured_slide_is_looked_at() -> None:
    look = look_of({"colors": {"accent": RED}})
    assert look is not None
    assert look.recolors


# Scenario: No colour chosen
def test_a_colour_that_cannot_be_drawn_is_no_look() -> None:
    assert clean_look({"colors": {"text": "red;}"}}) is None


# Scenario: Colours to choose from
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_the_colours_of_the_template_come_along(company: str | None) -> None:
    deck = _deck(company)
    painter = Painter(deck, bootstrap_strategies())
    palette = painter.drawing(deck.current.slides, "pt", "/f/").palette
    assert len(palette) >= 3
    assert len(set(palette)) == len(palette)
    assert all(each.startswith("#") and len(each) == 7 for each in palette)
