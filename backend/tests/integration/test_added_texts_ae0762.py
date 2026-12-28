"""Added texts, saved, judged in a real browser and made into files.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/added_texts_ae0762.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from tests.support.etiqueta_deck import deck_page, export_deck, reference_slides
from tests.support.insurance_deployment import serve_insurance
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

IN_THE_WAY = "text_in_the_way"


def _added(slide: Json, y: int, english: str = "Hi") -> Json:
    lists = {**cast(dict[str, Json], slide["lists"]), "added": [""]}
    texts = {"pt": {"added[0].title": "Oi"}, "en": {"added[0].title": english}}
    look = {"moves": {"added[0]": {"x": 0, "y": y}}}
    return {"index": 3, "lists": lists, "texts": texts, "look": look}


async def _found(page: Page) -> set[str]:
    answer = await page.client.get(
        f"{page.url}/slides/3/readability/pt", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return {str(issue["code"]) for issue in cast(list[Json], answer.json())}


# Scenario: In the way
@pytest.mark.parametrize(
    ("company", "free", "on_title"), [(None, 0, 770), (TEST_COMPANY, 700, 770)]
)
async def test_an_added_text_on_another_is_named(
    studio: Studio, company: str | None, free: int, on_title: int
) -> None:
    page = await studio.page(company, finished=True)
    places = {}
    for y in (free, on_title):
        saved = await page.put(_added(page.slide(3), y))
        assert saved.status_code == 200, saved.text
        places[y] = IN_THE_WAY in await _found(page)
    assert places == {free: False, on_title: True}


# Scenario: A box over another text
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
async def test_a_box_over_another_text_is_named(
    studio: Studio, company: str | None
) -> None:
    page = await studio.page(company, finished=True)
    start = None
    for y in range(400, 1200, 10):
        await page.put(_added(page.slide(3), y))
        if IN_THE_WAY in await _found(page):
            start = y
            break
    assert start is not None
    above = _added(page.slide(3), start - 10)
    await page.put(above)
    assert IN_THE_WAY not in await _found(page)

    boxed = {**cast(Json, above["look"]), "parts": {"added[0]": {"boxes": "#ffe082"}}}
    await page.put({**above, "look": boxed})

    assert IN_THE_WAY in await _found(page)


# Scenario: Kept with the carousel
# Scenario: Written in one language
async def test_it_is_saved_held_and_finished(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    await page.put(_added(page.slide(3), 0, english=""))
    held = await page.put({"index": 3, "approved": True})
    assert held.status_code == 422, held.text
    assert "point_empty" in held.text
    await page.put(_added(page.slide(3), 0))
    saved = await page.put({"index": 3, "approved": True})
    assert saved.status_code == 200, saved.text
    await page.load()
    assert cast(dict[str, Json], page.slide(3)["lists"])["added"] == [""]


# Scenario: An added text in the files
async def test_the_files_of_a_deck_with_added_texts_are_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_insurance(monkeypatch)
    added = [{"title": "Um texto meu", "body": "", "icon_name": "target"}]
    slides = [replace(each, added=added) for each in reference_slides()]
    page = deck_page(slides)
    assert len(await export_deck(page, tmp_path)) == 8
