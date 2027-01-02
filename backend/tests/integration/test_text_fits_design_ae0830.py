"""The longest texts of each contract in every design, in the exporter's browser.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/text_fits_design_ae0830.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families import reading
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external.playwright_clipped_text import clipped_slides
from rag_backend.infrastructure.external.playwright_export import _prepare_page
from tests.support.family_deck import family_project
from tests.support.family_limits import CONTRACTS, Written, written
from tests.support.family_pages import family_page, put_pictures

pytestmark = pytest.mark.integration

_MIDDLE = (
    ("summary", 4),
    ("content", 4),
    ("summary", 3),
    ("content", 3),
    ("content", 0),
    ("content", 0),
    ("content", 0),
)
"""Lists of four and of three in both of their turns, and a text in each of its turns."""

_CITED = {"source_id": "S1", "label": "Associação Brasileira das Indústrias de Massas"}


def _deck(contract: str, language: str, *, cited: bool) -> list[SlideData]:
    """A carousel in which every text is as long as ``contract`` allows."""
    given = Written(contract, language)
    made = [written(given, "intro")]
    for start, (slide_type, points) in enumerate(_MIDDLE):
        made.append(written(replace(given, start=start), slide_type, points))
    numbered = [
        replace(slide, slide_number=at, citation=_CITED if cited and at > 1 else None)
        for at, slide in enumerate(made, start=1)
    ]
    return [*numbered, SlideData(len(made) + 1, "cta", "", "")]


# Scenario: The browser finds every text in its place
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("contract", CONTRACTS)
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize("full", [True, False], ids=["pictures-source", "bare"])
async def test_every_text_is_in_its_place(
    family: str, contract: str, language: str, tmp_path: Path, *, full: bool
) -> None:
    put_pictures(tmp_path)
    slides = _deck(contract, language, cited=full)
    project = replace(
        family_project(family),
        language=language,
        presentation_policy_version=contract,
        slide_count=len(slides),
    )
    shown = None if full else frozenset[int]()
    with patch.object(reading, "artwork_slide_numbers", return_value=shown):
        html = run_design(
            project, slides, template=CarouselTemplateBuilder(), language=language
        )
    assert ("Fonte:" in html or "Source:" in html) is full
    config = ExportConfig(template=family)
    async with family_page(html, tmp_path, config) as page:
        await _prepare_page(page, config)
        assert await clipped_slides(page, ".ig-slide-inner") == frozenset()
