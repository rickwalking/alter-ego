"""Every cover with the longest small text it may have, and with none.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/cover_text_whole_ae0828.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external.playwright_clipped_text import clipped_slides
from rag_backend.infrastructure.external.playwright_export import (
    _CSS_INJECTION_BASE,
    _prepare_page,
)
from rag_backend.infrastructure.external.playwright_export_pov import (
    pov_export_injection,
)
from tests.support.family_deck import DeckCase, draw_slides, family_deck
from tests.support.family_pages import family_page, put_pictures
from tests.support.personal_baseline.inputs import MODE_POV, personal_project

pytestmark = pytest.mark.integration

_SLIDE = ".ig-slide-inner"
_TITLE = "O Copilot escreve código mais rápido do que você revisa hoje"
_SENTENCE = (
    "O Copilot escreve uma função em 10 segundos e você leva a manhã toda para "
    "entender bem isso"
)


# Scenario: The cover has room for a sentence
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("said", [_SENTENCE[:52], _SENTENCE, ""])
async def test_every_design_draws_the_cover(
    family: str, said: str, tmp_path: Path
) -> None:
    put_pictures(tmp_path)
    slides = family_deck(DeckCase())
    slides[0] = replace(slides[0], heading=_TITLE, body=said)
    config = ExportConfig(template=family)
    async with family_page(draw_slides(family, slides), tmp_path, config) as page:
        await _prepare_page(page, config)
        assert await clipped_slides(page, _SLIDE) == frozenset()


# Scenario: The cover has room for a sentence
@pytest.mark.parametrize(
    ("mode", "version", "said"),
    [
        (MODE_POV, "pov_hook_v2", _SENTENCE[:52]),
        (MODE_POV, "pov_hook_v2", ""),
        ("educational", "educational_v2", _SENTENCE),
        ("educational", "educational_v2", ""),
    ],
)
async def test_the_built_in_cover_draws_it(
    mode: str, version: str, said: str, tmp_path: Path
) -> None:
    project = replace(
        personal_project(MODE_POV),
        content_mode=mode,
        presentation_policy_version=version,
        slide_count=8,
    )
    html = run_design(
        project,
        [SlideData(1, "intro", _TITLE, said)],
        template=CarouselTemplateBuilder(),
        strategy_registry=bootstrap_strategies(),
    )
    async with family_page(html, tmp_path, ExportConfig()) as page:
        await page.evaluate(_CSS_INJECTION_BASE)
        await page.evaluate(pov_export_injection(hd=False))
        assert await clipped_slides(page, _SLIDE) == frozenset()
