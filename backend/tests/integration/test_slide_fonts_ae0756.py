"""Choosing a font over HTTP, and waiting for it in the exporter's browser.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/slide_fonts_ae0756.feature
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast

import pytest
from playwright.async_api import Page as BrowserPage
from playwright.async_api import Route, async_playwright

from rag_backend.api.routes.carousels import republish, slide_editor_fit
from rag_backend.application.services.carousel.editorial_finalize import (
    CarouselFinalizeResult,
)
from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    font_file,
)
from rag_backend.domain.slide_fonts import (
    FAMILY_NAMES,
    FontsUnreachableError,
    font_address,
)
from rag_backend.infrastructure.external.playwright_fonts import (
    load_chosen_fonts,
    open_address,
)
from tests.support.slide_editor_pages import (
    STUDIOS,
    Json,
    Studio,
    companies,
    studio,
    workflow,
)

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

LORA: Json = {"index": 3, "look": {"texts": {"pt": {"heading": {"family": "Lora"}}}}}
_FONT = "https://fonts.gstatic.com/lora.ttf"
_SHEET = f"@font-face{{font-family:Lora;font-weight:400 700;src:url({_FONT})}}"
_PLACE = "http://slides.invalid/"
_CHOSEN = (
    f'<link rel="stylesheet" href="{font_address("Lora")}">'
    "<slide-text style=\"font-family:'Lora',sans-serif;font-weight:700\">"
    "Atenção</slide-text>"
)


@asynccontextmanager
async def _opened(body: str, *, sheet: bool, font: bool) -> AsyncIterator[BrowserPage]:
    """A page with ``body``, its stylesheet and its font, or without them."""

    async def answer(route: Route) -> None:
        address = route.request.url
        if address == _PLACE:
            await route.fulfill(body=body, content_type="text/html; charset=utf-8")
        elif address == _FONT and font:
            await route.fulfill(
                path=font_file("Gabarito.ttf"),
                headers={"Access-Control-Allow-Origin": "*"},
            )
        elif address != _FONT and sheet:
            await route.fulfill(body=_SHEET, content_type="text/css")
        else:
            await route.abort()

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page()
        await page.route("**", answer)
        await open_address(page, _PLACE)
        yield page
        await browser.close()


# Scenario: A chosen font is drawn and kept
async def test_the_page_waits_for_the_font() -> None:
    ready = "[...document.fonts].map((face) => face.status)"
    async with _opened(_CHOSEN, sheet=True, font=True) as page:
        await load_chosen_fonts(page)
        assert await page.evaluate(ready) == ["loaded"]


# Scenario: The font does not come
@pytest.mark.parametrize("sheet", [False, True])
async def test_a_font_that_does_not_come_stops_the_files(*, sheet: bool) -> None:
    async with _opened(_CHOSEN, sheet=sheet, font=False) as page:
        with pytest.raises(FontsUnreachableError):
            await load_chosen_fonts(page)


# Scenario: Nobody chose a font
async def test_other_pages_wait_for_nothing() -> None:
    async with _opened("<p>Texto</p>", sheet=False, font=False) as page:
        await load_chosen_fonts(page)


# Scenario: A chosen font is drawn and kept
# Scenario: A person sees which fonts there are
@pytest.mark.parametrize("company", STUDIOS)
async def test_every_studio_can_choose(studio: Studio, company: str | None) -> None:
    page = await studio.page(company, finished=True)
    fonts = cast(list[Json], page.seen["fonts"])
    assert [font["name"] for font in fonts] == list(FAMILY_NAMES)
    assert fonts[5] == {
        "name": "Anton",
        "lightest": 400,
        "heaviest": 400,
        "italic": False,
        "address": font_address("Anton"),
    }
    saved = await page.put(LORA)
    assert saved.status_code == 200, saved.text
    drawn = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
    assert "font-family:'Lora'" in drawn.json()["page"]


# Scenario: The font does not come
async def test_the_person_is_told(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _late(*_args: object) -> frozenset[int]:
        raise FontsUnreachableError

    page = await studio.page(None, finished=True)
    assert (await page.put(LORA)).status_code == 200
    monkeypatch.setattr(slide_editor_fit, "overflowing", _late)
    refused = await page.put({**LORA, "approved": True})
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "fonts_unreachable"


# Scenario: The font does not come
async def test_a_finish_without_the_font_can_be_repeated(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _none(*_args: object) -> frozenset[int]:
        return frozenset()

    async def _late(*_args: object) -> None:
        raise FontsUnreachableError

    async def _made(*_args: object) -> CarouselFinalizeResult:
        return CarouselFinalizeResult(completed=True, errors=())

    page = await studio.page(None, finished=True)
    monkeypatch.setattr(slide_editor_fit, "overflowing", _none)
    monkeypatch.setattr(republish, "republish_completed_carousel", _late)
    assert (await page.put(LORA)).status_code == 200
    await page.approve_all()
    refused = await page.finish()
    assert refused.status_code == 422
    assert refused.json()["detail"] == "fonts_unreachable"

    monkeypatch.setattr(republish, "republish_completed_carousel", _made)
    await page.load()
    assert (await page.finish()).status_code == 200
