"""Coloured slides of the paper template, drawn and judged in a real browser.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/slide_colors_ae0758.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from rag_backend.domain.constants.slop_rules import SLOP_COLOR
from tests.support.etiqueta_deck import (
    deck_page,
    export_deck,
    export_violations,
    reference_slides,
)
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

NAVY, CREAM, RED = "#101040", "#f4efe6", "#c4302b"
READABLE: Json = {"ground": NAVY, "text": CREAM, "accent": RED, "boxes": "#ffe08a"}


def _colored(colors: Json) -> str:
    slides = [replace(each, look={"colors": colors}) for each in reference_slides()]
    return deck_page(slides)


# Scenario: A slide of a company
async def test_the_files_of_a_coloured_deck_are_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_insurance(monkeypatch)
    page = _colored(READABLE)
    assert page.count(" data-colored style=") == 8
    assert len(await export_deck(page, tmp_path)) == 8


# Scenario: Only a person may do that
async def test_the_template_may_not_use_the_colour(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_insurance(monkeypatch)
    page = deck_page(reference_slides()).replace(
        "</style>\n</head>", ".slide{--ground:#101040!important}</style></head>"
    )
    found = await export_violations(page, tmp_path)
    assert SLOP_COLOR in {each.code for each in found}


async def _hidden(page: Page, number: int) -> bool:
    answer = await page.client.get(
        f"{page.url}/slides/{number}/readability/pt", headers=page.headers
    )
    assert answer.status_code == 200, answer.text
    return bool(cast(list[Json], answer.json()))


# Scenario: A colour that hides a text
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
async def test_a_colour_that_hides_the_texts_is_named(
    studio: Studio, company: str | None
) -> None:
    page = await studio.page(company, finished=True)
    ground = {} if company else {"backdrop": {"source": "flat", "color": NAVY}}
    for text, hidden in ((CREAM, False), ("#16164a", True)):
        look = {**ground, "colors": {"ground": NAVY, "text": text}}
        saved = await page.put({"index": 3, "look": look})
        assert saved.status_code == 200, saved.text
        assert await _hidden(page, 3) is hidden
