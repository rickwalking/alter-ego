"""Items in colours of their own, drawn and judged in a real browser.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/item_colors_ae0763.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from tests.support.etiqueta_deck import deck_page, export_deck, reference_slides
from tests.support.insurance_deployment import serve_insurance

pytestmark = pytest.mark.integration

NAVY, RED = "#101040", "#c4302b"


# Scenario: One label or tick box of a company
# Scenario: A box under an added text
async def test_the_files_of_a_deck_with_coloured_items_are_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_insurance(monkeypatch)
    own = {"accent": RED, "boxes": NAVY}
    look = {
        "parts": {"features[0]": own, "added[0]": own},
        "moves": {"added[0]": {"x": 200, "y": 0}},
    }
    added = [{"title": "Um texto meu", "body": "", "icon_name": "target"}]
    slides = [replace(each, look=look, added=added) for each in reference_slides()]
    page = deck_page(slides)
    assert page.count(" data-colored") >= 8
    assert len(await export_deck(page, tmp_path)) == 8
