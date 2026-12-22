"""The ``etiqueta`` slides in the browser the exporter uses.

Gherkin: tests/features/etiqueta_template.feature
"""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image
from playwright.async_api import async_playwright

from rag_backend.domain.protocols import ExportConfig
from rag_backend.domain.slide_objects import SLIDE_OBJECTS
from rag_backend.infrastructure.external.playwright_export import (
    PlaywrightExportService,
)
from rag_backend.infrastructure.external.playwright_geometry import (
    PlaywrightExportPreflightError,
)
from tests.support.etiqueta_deck import deck_page, reference_slides, visual
from tests.support.insurance_deployment import serve_insurance

_MARK = "seguros-de-vida-mark.svg"
_PUBLIC = Path(__file__).resolve().parents[3] / "frontend/public"
_HEADING = "Quem recebe o seguro é a pessoa que está escrita na apólice hoje"
_BODY = ("A regra vale para quem está escrito na apólice, com exceções. " * 4)[:200]
_LABEL = "Conceição Ângela Zã"
_CITATION = {"source_id": "S1", "label": "Lei 15.040/2024, " + "a" * 43}


@pytest.fixture(autouse=True)
async def _browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """CI always has the browser; a machine without it skips."""
    serve_insurance(monkeypatch)
    async with async_playwright() as playwright:
        installed = Path(playwright.chromium.executable_path).exists()
        if not installed:
            try:
                await (await playwright.chromium.launch()).close()
            except Exception:
                if os.environ.get("GATES_REQUIRE_ALL") == "1":
                    raise
                pytest.skip("the slide export browser is not installed")


async def _export(page: str, folder: Path, *, hd: bool = False) -> list[str]:
    images = folder / "images"
    images.mkdir(parents=True, exist_ok=True)
    (images / _MARK).write_bytes((_PUBLIC / _MARK).read_bytes())
    config = ExportConfig(hd=hd, template="etiqueta")
    return await PlaywrightExportService.export_slides(page, str(folder), config)


async def _violations(page: str, folder: Path) -> set[tuple[str, int | None]]:
    with pytest.raises(PlaywrightExportPreflightError) as caught:
        await _export(page, folder)
    assert caught.value.report is not None
    return {(item.code, item.slide_number) for item in caught.value.report.violations}


# Scenario: Export the reference deck
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize(("hd", "size"), [(False, (1080, 1350)), (True, (2160, 2700))])
async def test_the_reference_deck_exports_in_both_sizes(
    tmp_path: Path, language: str, size: tuple[int, int], *, hd: bool
) -> None:
    paths = await _export(deck_page(reference_slides(), language), tmp_path, hd=hd)
    assert [Path(path).name for path in paths] == [
        f"slide_{n}.jpg" for n in range(1, 9)
    ]
    for path in paths:
        with Image.open(path) as image:
            assert image.size == size


# Scenario: Longest copy
# Scenario: Long name on a label
@pytest.mark.parametrize("start", range(0, len(SLIDE_OBJECTS), 4))
async def test_the_longest_copy_and_labels_pass_the_checks(
    tmp_path: Path, start: int
) -> None:
    slides = reference_slides()
    for index, item in enumerate(SLIDE_OBJECTS[start : start + 4], 2):
        name = _LABEL[: item.max_chars]
        slides[index] = replace(
            slides[index],
            heading=_HEADING,
            body=_BODY,
            citation=_CITATION,
            visual=visual(item.key, *[(name, name)] * len(item.labels)),
        )
    points = [{"icon_name": "eye", "title": _HEADING[:60], "body": _BODY[:90]}] * 3
    for index in (1, 6):
        slides[index] = replace(slides[index], heading=_HEADING, summary_points=points)
    assert len(await _export(deck_page(slides), tmp_path)) == 8


# Scenario: A font does not load
async def test_a_broken_font_stops_the_export(tmp_path: Path) -> None:
    page = deck_page(reference_slides()).replace("base64,AAEAAA", "base64,BBBBBB")
    assert await _violations(page, tmp_path) == {("font_unavailable", None)}


# Scenario: Longest copy
async def test_copy_that_reaches_the_footer_stops_the_export(tmp_path: Path) -> None:
    slides = reference_slides()
    slides[2] = replace(slides[2], body=_BODY * 6)
    assert await _violations(deck_page(slides), tmp_path) == {
        ("layout_copy_overflow", 3)
    }


async def test_a_mark_that_does_not_load_stops_the_export(tmp_path: Path) -> None:
    page = deck_page(reference_slides()).replace(_MARK, "missing.svg")
    assert ("image_load_failed", 8) in await _violations(page, tmp_path)


async def test_a_page_without_slides_stops_the_export(tmp_path: Path) -> None:
    page = deck_page([])
    assert await _violations(page, tmp_path) == {("layout_missing_region", None)}
