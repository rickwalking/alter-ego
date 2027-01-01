"""What the editor may change on a drawn slide, and the pages its browser test opens.

Gherkin: frontend/tests/features/slide-colors-ae0758.feature
"""

from __future__ import annotations

import re

import pytest

from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.application.services.carousel_template.slide_colors import neon_names
from rag_backend.domain.models.slide_look import Colors
from tests.support.editor_pages import INVITED_KEY, PAGES_DIR, editor_pages
from tests.support.family_deck import DeckCase, draw_family
from tests.support.served_companies import serve_companies

_STYLE = re.compile(r'class="ig-slide-inner"[^>]*? style="([^"]*)"')
_NAME = re.compile(r"(?:^|;)([\w-]+):")
_RED = "#ff0000"


# Scenario: The slide in the editor has the colours of the files
def test_the_browser_test_opens_what_is_drawn_today(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch, INVITED_KEY)
    drawn = dict(editor_pages())
    kept = {each.name: each.read_text(encoding="utf-8") for each in PAGES_DIR.iterdir()}
    assert kept.keys() == drawn.keys()
    stale = [name for name, page in drawn.items() if kept[name] != page]
    assert stale == [], "run: uv run python -m tests.support.editor_pages"


# Scenario: The slide in the editor has the colours of the files
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("pictures", [False, True])
def test_a_design_keeps_its_own_names_apart(family: str, *, pictures: bool) -> None:
    """A colour a person chooses is a rule: the style of the slide would win over it."""
    chosen = neon_names(Colors(text=_RED, accent=_RED, boxes=_RED)).keys()
    page = draw_family(family, DeckCase("pt", pictures=pictures))
    names = {name for style in _STYLE.findall(page) for name in _NAME.findall(style)}
    assert names
    assert names.isdisjoint({*chosen, "color"})
