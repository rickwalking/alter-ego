"""The font a person chooses for a text, as it is drawn.

Gherkin: tests/features/slide_fonts_ae0756.feature
"""

from __future__ import annotations

import html
import re
from dataclasses import replace

import pytest

from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.application.services.carousel_template.word_runs import text_css
from rag_backend.domain.models.slide_look import TextStyle, clean_look
from rag_backend.domain.slide_fonts import FAMILIES, FAMILY_NAMES, font_address
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

_SIZE = re.compile(r"font-size:(\d+)px[^>]*>\s*<slide-text[^>]*'(?:Unbounded|Caveat)'")
_CHOSEN = "display=block"
LONG = "Quem recebe o seguro de vida quando a família muda de casa"


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    return open_deck(CarouselSource(project, slide_rows(project), {}))


def _page(company: str | None, family: str | None) -> str:
    deck = _deck(company)
    slides = list(deck.current.slides)
    if family:
        look = {"texts": {"pt": {"heading": {"family": family}}}}
        texts = {"pt": {**slides[2].texts["pt"], "heading": LONG}}
        slides[2] = replace(slides[2], look=clean_look(look), texts=texts)
    return Painter(deck, bootstrap_strategies()).final_page(slides, "pt")


# Scenario: A chosen font is drawn and kept
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_the_page_asks_for_the_chosen_font_alone(company: str | None) -> None:
    page = _page(company, "Playfair Display")
    address = html.escape(font_address("Playfair Display"))
    assert page.count(_CHOSEN) == 1
    head = page.partition("</head>")[0]
    assert f'<link href="{address}" rel="stylesheet">' in head
    assert "font-family:'Playfair Display',sans-serif;font-synthesis:none" in page


# Scenario: Nobody chose a font
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_other_carousels_ask_for_nothing_new(company: str | None) -> None:
    page = _page(company, None)
    assert _CHOSEN not in page
    assert "font-synthesis" not in page


# Scenario: Only what a family has
@pytest.mark.parametrize(
    ("family", "asked", "drawn"),
    [("Anton", 900, 400), ("Oswald", 100, 200), ("Inter", 900, 900)],
)
def test_the_nearest_weight_is_drawn(family: str, asked: int, drawn: int) -> None:
    style = TextStyle.model_validate({"family": family, "weight": asked})
    css = text_css(style, weighed=True)
    assert f"font-weight:{drawn}" in css
    assert "font-synthesis:none" in css
    assert "font-weight" not in text_css(style, weighed=False)


# Scenario: Only what a family has
def test_the_address_names_only_what_there_is() -> None:
    assert font_address("Anton").endswith("?family=Anton&display=block")
    assert "family=Oswald:wght@200..700&" in font_address("Oswald")
    assert "Inter:ital,wght@0,100..900;1,100..900&" in font_address("Inter")
    assert tuple(FAMILIES) == FAMILY_NAMES


# Scenario: The company template makes room
def test_a_wider_family_is_set_smaller() -> None:
    wide, narrow = (
        int(found[1])
        for family in ("Unbounded", "Caveat")
        if (found := _SIZE.search(_page(TEST_COMPANY, family)))
    )
    assert wide < narrow
