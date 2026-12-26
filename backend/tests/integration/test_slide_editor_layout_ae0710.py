"""The drawing to edit and the page of the final files, in the exporter's browser.

Needs it once per machine: ``uv run playwright install chromium-headless-shell``.

Gherkin: tests/features/slide_editor_ae0710.feature
"""

from __future__ import annotations

from dataclasses import replace
from typing import cast

import pytest
from playwright.async_api import Browser, async_playwright

from rag_backend.application.services.carousel_template.css.export_canvas import (
    EXPORT_CANVAS_CSS,
)
from rag_backend.application.services.carousel_template.css.export_pov import (
    pov_export_css,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.infrastructure.external.playwright_clipped_text import open_with_files
from rag_backend.modules.slide_editor.application.deck import CarouselSource, open_deck
from rag_backend.modules.slide_editor.application.drawing import (
    Painter,
    drawing_file,
)
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

Line = tuple[str, int, int, int, int, str]

_LINES = """
() => {
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const found = [];
  while (walker.nextNode()) {
    const text = walker.currentNode;
    const own = getComputedStyle(text.parentElement);
    if (!text.data.trim()) continue;
    const range = document.createRange();
    range.selectNodeContents(text);
    for (const box of range.getClientRects()) {
      found.push([text.data, ...[box.x, box.y, box.width, box.height].map(Math.round),
        [own.fontSize, own.fontWeight, own.color].join(' ')]);
    }
  }
  return found;
}
"""

_HOLD_STILL = """
() => document.getAnimations().forEach((moving) => {
  moving.pause();
  moving.currentTime = 0;
})
"""
"""The swipe hint pulses, so two pages are measured at the same moment of it."""

_EXPORT_RULES = {
    None: f"<style>{EXPORT_CANVAS_CSS}{pov_export_css(hd=False)}</style>",
    TEST_COMPANY: "",
}
"""What the exporter adds to a personal page before it takes the pictures."""


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


async def _lines(browser: Browser, painter: Painter, page_html: str) -> list[Line]:
    """Every line of text of a page: its words, its place and its letters."""
    page = await browser.new_page(viewport={"width": 1400, "height": 1800})
    await page.route("https://**", lambda route: route.abort())
    project = painter.deck.project
    await open_with_files(page, page_html, lambda name: drawing_file(project, name))
    await page.evaluate("document.fonts.ready")
    await page.evaluate(_HOLD_STILL)
    return cast(list[Line], await page.evaluate(_LINES))


# Scenario: Typing changes the slide
# Scenario: The size of a text
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
@pytest.mark.parametrize("sizes", [{}, {"heading": 1, "summary_points[0].title": -1}])
async def test_the_drawing_places_every_line_like_the_final_files(
    company: str | None, sizes: dict[str, int]
) -> None:
    project = new_project(company)
    project.status = "completed"
    deck = open_deck(CarouselSource(project, slide_rows(project), {}))
    painter = Painter(deck, bootstrap_strategies())
    slides = [replace(each, sizes={"pt": sizes}) for each in deck.current.slides]
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        exported = f"{painter.final_page(slides, 'pt')}{_EXPORT_RULES[company]}"
        final = await _lines(browser, painter, exported)
        drawn = await _lines(browser, painter, painter.drawing(slides, "pt", "").page)
        await browser.close()
    assert len(final) > len(slides)
    assert drawn == final


_COVERED = """() => [...document.querySelectorAll('[data-edit]')].flatMap(each => {
  const line = each.getClientRects()[0];
  if (!line || !each.textContent.trim()) return [];
  const range = document.createRange();
  range.selectNodeContents(each);
  const text = range.getClientRects()[0] ?? line;
  const hit = document.elementFromPoint(
    text.left + text.width / 2, text.top + text.height / 2);
  return hit?.closest('[data-edit]') === each ? [] : [each.dataset.edit];
})"""
"""The texts whose first line cannot be clicked, because something lies over it."""


# Scenario: Every text on a slide can be clicked
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
async def test_every_text_can_be_clicked(company: str | None) -> None:
    project = new_project(company)
    project.status = "completed"
    deck = open_deck(CarouselSource(project, slide_rows(project), {}))
    painter = Painter(deck, bootstrap_strategies())
    drawing = painter.drawing(deck.current.slides, "pt", "").page
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page(viewport={"width": 1400, "height": 14_000})
        await page.route("https://**", lambda route: route.abort())
        await open_with_files(page, drawing, lambda name: drawing_file(project, name))
        covered = await page.evaluate(_COVERED)
        texts = await page.locator("[data-edit]").count()
        await browser.close()
    assert texts > len(deck.current.slides)
    assert covered == []
