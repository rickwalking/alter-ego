"""The layout of a slide that has points."""

from dataclasses import replace
from html import unescape
from typing import cast

import pytest

from rag_backend.application.services.carousel_template.strategies.registry import (
    SlideLayoutRegistry,
    bootstrap_strategies,
)
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from rag_backend.modules.slide_editor.application.work import accept
from rag_backend.modules.slide_editor.domain.models import SlideWork
from tests.support.slide_editor import new_project, slide_rows

HERO = "hero_content"
POINT = {"icon_name": "target", "title": "One", "body": "First"}


@pytest.fixture
def registry() -> SlideLayoutRegistry:
    return bootstrap_strategies()


# Scenario: A slide that has only points shows them
@pytest.mark.parametrize("body", ["", "  ", None])
@pytest.mark.parametrize(
    ("slide_type", "field", "layout"),
    [
        ("summary", "summary_points", "summary_grid"),
        ("content", "stats", "stat_card_grid"),
        ("content", "features", "feature_grid"),
    ],
)
def test_points_without_a_main_text_are_drawn(
    registry: SlideLayoutRegistry,
    slide_type: str,
    field: str,
    layout: str,
    body: str | None,
) -> None:
    slide: dict[str, object] = {"heading": "Overview", "body": body, field: [POINT]}
    found = registry.find_for_slide(slide_type, preferred=HERO, slide=slide)
    assert found.strategy_name == layout


# Scenario: A slide with a main text keeps its layout
@pytest.mark.parametrize(
    "slide",
    [
        {"heading": "Overview", "body": "Text", "features": [POINT]},
        {"heading": "Overview", "body": ""},
        {"heading": "Overview", "body": "", "features": []},
    ],
)
def test_other_slides_keep_the_preferred_layout(
    registry: SlideLayoutRegistry, slide: dict[str, object]
) -> None:
    found = registry.find_for_slide("content", preferred=HERO, slide=slide)
    assert found.strategy_name == HERO


# Scenario: The points of a summary or closing slide are drawn beside its main text
@pytest.mark.parametrize("chosen", [HERO, "insight_quote", "stat_card_grid"])
@pytest.mark.parametrize(
    ("slide_type", "field", "layout"),
    [
        ("summary", "summary_points", "summary_grid"),
        ("closing", "features", "feature_grid"),
    ],
)
def test_the_points_a_slide_needs_are_drawn(
    registry: SlideLayoutRegistry,
    chosen: str,
    slide_type: str,
    field: str,
    layout: str,
) -> None:
    slide: dict[str, object] = {"heading": "Now", "body": "Text"}
    without = registry.find_for_slide(slide_type, preferred=chosen, slide=slide)
    assert without.strategy_name != layout
    slide[field] = [POINT]
    found = registry.find_for_slide(slide_type, preferred=chosen, slide=slide)
    assert found.strategy_name == layout


# Scenario: Numbers chosen for a summary slide stay
def test_chosen_numbers_stay(registry: SlideLayoutRegistry) -> None:
    slide: dict[str, object] = {
        "heading": "Now",
        "body": "Text",
        "stats": [{"value": "3", "label": "One"}],
        "summary_points": [POINT],
    }
    found = registry.find_for_slide("summary", preferred="stat_card_grid", slide=slide)
    assert found.strategy_name == "stat_card_grid"


# Scenario: The points of a summary or closing slide are drawn beside its main text
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize("slide_type", ["summary", "closing"])
def test_the_final_page_shows_every_point(slide_type: str, language: str) -> None:
    project = new_project(None, slide_layout_strategy=HERO, status="completed")
    deck = open_deck(CarouselSource(project, slide_rows(project), {}))
    record = next(each for each in deck.records if each["slide_type"] == slide_type)
    index = cast(int, record["slide_index"])
    slides = accept(
        [replace(each, approved=False) for each in deck.current.slides],
        [SlideWork(index, {language: {"body": "O texto principal."}})],
    )
    page = unescape(Painter(deck, bootstrap_strategies()).final_page(slides, language))
    payload = cast(dict[str, object], record[f"presentation_{language}"])
    points = cast(
        list[dict[str, str]], payload.get("summary_points") or payload.get("actions")
    )
    assert "O texto principal." in page
    assert len(points) >= 3
    for point in points:
        assert point["title"] in page
