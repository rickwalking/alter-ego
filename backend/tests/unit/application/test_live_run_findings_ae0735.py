"""The layout of a slide that has only points (AE-0735)."""

import pytest

from rag_backend.application.services.carousel_template.strategies.registry import (
    SlideLayoutRegistry,
    bootstrap_strategies,
)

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
        {"heading": "Overview", "body": "Text", "summary_points": [POINT]},
        {"heading": "Overview", "body": ""},
        {"heading": "Overview", "body": "", "summary_points": []},
    ],
)
def test_other_slides_keep_the_preferred_layout(
    registry: SlideLayoutRegistry, slide: dict[str, object]
) -> None:
    found = registry.find_for_slide("summary", preferred=HERO, slide=slide)
    assert found.strategy_name == HERO
