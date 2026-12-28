"""Another closing line, saved, held, finished and drawn again.

Gherkin: tests/features/closing_line_ae0763.feature
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from PIL import Image

from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    Json,
    Page,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

LINE = "closing_line"


def _draw_pictures(folder: Path) -> None:
    """Pictures heavy enough to count as made."""
    images = folder / "images"
    images.mkdir(parents=True, exist_ok=True)
    for number in range(1, 11):
        picture = Image.effect_noise((540, 675), 80).convert("RGB")
        picture.save(images / f"slide_{number}.jpg", "JPEG")


def _last(page: Page) -> Json:
    return cast(list[Json], page.seen["slides"])[-1]


def _line(page: Page, language: str) -> str:
    texts = cast(dict[str, dict[str, str]], _last(page)["texts"])
    return texts[language][LINE]


# Scenario: Another line in the files
# Scenario: Left empty
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
async def test_the_line_is_saved_held_and_kept(
    studio: Studio, company: str | None
) -> None:
    page = await studio.page(company, finished=True)
    index, english = _last(page)["index"], _line(page, "en")
    _draw_pictures(studio.folder)
    await page.put({"index": index, "texts": {"pt": {LINE: ""}}})
    held = await page.put({"index": index, "approved": True})
    assert held.status_code == 422, held.text
    assert "closing_line_empty" in held.text
    await page.put({"index": index, "texts": {"pt": {LINE: "Conte sua história"}}})
    saved = await page.put({"index": index, "approved": True})
    assert saved.status_code == 200, saved.text
    finished = await page.finish()
    assert finished.is_success, finished.text
    await page.load()
    assert _line(page, "pt") == "Conte sua história"
    assert _line(page, "en") == english
