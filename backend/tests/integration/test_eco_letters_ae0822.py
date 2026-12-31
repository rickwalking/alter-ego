"""The drawn letters of the echo design in the exporter's browser.

Gherkin: tests/features/eco_design_ae0822.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external.playwright_export import _prepare_page
from tests.support.family_deck import DeckCase, draw_family, family_project
from tests.support.family_pages import family_page, put_pictures

_ECO = "eco"
_MET = """() => [...document.querySelectorAll('svg.shapes text')].flatMap(each => {
  const a = each.getBoundingClientRect();
  const slide = each.closest('.ig-slide-inner');
  const area = slide.getBoundingClientRect();
  const over = [...slide.querySelectorAll('[data-block]')].filter(block => {
    const b = block.getBoundingClientRect();
    return !each.closest('.figure') && !block.matches('.steps')
      && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0
      && a.top + a.height / 2 > b.top && a.top + a.height / 2 < b.bottom;
  });
  const out = a.left < area.left || a.right > area.right
    || a.top + a.height / 2 < area.top || a.top + a.height / 2 > area.bottom;
  return out || over.length ? [[each.textContent, out, over.length]] : [];
})"""
_COUNT = "() => document.querySelectorAll('svg.shapes text').length"
_BODY = "O forno assa por igual. A lei revogou a portaria 88 de 2009."
_LOUD = [
    SlideData(1, "intro", "O forno decide o bolo", "O forno quente faz o bolo."),
    SlideData(2, "content", "O forno decide o bolo", "O **forno quente** ajuda."),
    SlideData(3, "content", "O forno decide o bolo", "O forno faz o bolo."),
    SlideData(4, "content", "O forno decide o bolo", "O bolo pede forno."),
    SlideData(5, "content", "O forno mudou", _BODY),
    SlideData(6, "cta", "", "", closing_line="E o seu forno?"),
]


async def _letters(page_html: str, folder: Path) -> tuple[object, int]:
    put_pictures(folder)
    config = ExportConfig(template=_ECO)
    async with family_page(page_html, folder, config) as page:
        await _prepare_page(page, config)
        return await page.evaluate(_MET), int(await page.evaluate(_COUNT))


# Scenario: Drawn letters stay on the slide and off the texts
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize("pictures", [False, True])
@pytest.mark.parametrize("longest", [False, True])
async def test_drawn_letters_meet_nothing(
    language: str, tmp_path: Path, *, pictures: bool, longest: bool
) -> None:
    case = DeckCase(language, longest=longest, pictures=pictures)
    met, _count = await _letters(draw_family(_ECO, case), tmp_path)
    assert met == []


# Scenario: Drawn letters stay on the slide and off the texts
async def test_every_way_to_say_a_word_aloud_keeps_its_place(tmp_path: Path) -> None:
    project = replace(family_project(_ECO), slide_count=len(_LOUD))
    page = run_design(project, _LOUD, template=CarouselTemplateBuilder(), language="pt")
    met, count = await _letters(page, tmp_path)
    assert met == []
    assert count > 40
