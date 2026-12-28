"""Moved parts, drawn and judged in a real browser.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/move_parts_ae0760.feature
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

IN_THE_WAY, UNREADABLE = "text_in_the_way", "text_unreadable"
NAVY = "#16164a"


def _moved(**moves: Json) -> Json:
    return {"moves": moves}


async def _found(page: Page, look: Json) -> set[str]:
    saved = await page.put({"index": 3, "look": look})
    assert saved.status_code == 200, saved.text
    answer = await page.client.get(
        f"{page.url}/slides/3/readability/pt", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return {str(issue["code"]) for issue in cast(list[Json], answer.json())}


# Scenario: The company template
async def test_the_files_of_a_deck_with_moves_are_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_insurance(monkeypatch)
    look = _moved(heading={"x": 0, "y": -500}, drawing={"x": 90, "y": 200})
    slides = [replace(each, look=look) for each in reference_slides()]
    page = deck_page(slides)
    assert page.count("<style data-moves>") == 8
    assert len(await export_deck(page, tmp_path)) == 8


# Scenario: A part in the way
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
async def test_a_part_in_the_way_is_named(studio: Studio, company: str | None) -> None:
    page = await studio.page(company, finished=True)
    title = str(cast(dict[str, Json], page.slide(3)["texts"])["pt"]["heading"])
    assert title
    assert IN_THE_WAY not in await _found(page, _moved(heading={"x": 20, "y": -20}))
    assert IN_THE_WAY in await _found(page, _moved(heading={"x": 0, "y": -1300}))
    assert IN_THE_WAY in await _found(page, _moved(heading={"x": 0, "y": 90}))


# Scenario: Close is not in the way
async def test_a_title_may_come_close_to_the_number_above_it(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    assert IN_THE_WAY not in await _found(page, _moved(heading={"x": 0, "y": -30}))
    assert IN_THE_WAY in await _found(page, _moved(heading={"x": 0, "y": -60}))


# Scenario: A part in the way
# Scenario: The template is judged without the moves
async def test_only_a_part_in_the_way_holds_the_slide(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    off = _moved(heading={"x": 0, "y": -1300})
    await page.put({"index": 3, "look": off})
    refused = await page.put({"index": 3, "approved": True})
    assert refused.status_code == 422, refused.text
    assert IN_THE_WAY in refused.text
    above = _moved(heading={"x": 0, "y": -500})
    await page.put({"index": 3, "look": above})
    saved = await page.put({"index": 3, "approved": True})
    assert saved.status_code == 200, saved.text


# Scenario: Only what was moved is read
async def test_only_the_moved_text_is_read(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    dark = {"pt": {"heading": {"color": NAVY}, "body": {"color": "#ee7258"}}}
    beside = _moved(heading={"x": 10, "y": -10})
    assert await _found(page, beside) == set()
    assert UNREADABLE in await _found(page, {**beside, "texts": dark})


# Scenario: Only what was moved is read
async def test_a_moved_text_over_the_drawing_is_read(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    assert UNREADABLE in await _found(page, _moved(heading={"x": 40, "y": -260}))
