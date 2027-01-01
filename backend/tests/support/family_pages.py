"""Open the page of a design family in the exporter's browser, without the network."""

from __future__ import annotations

import base64
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from PIL import Image
from playwright.async_api import Page, Route, async_playwright

from rag_backend.domain.protocols import ExportConfig
from rag_backend.domain.slide_fonts import font_address
from rag_backend.infrastructure.external.playwright_export import (
    CHROMIUM_EXPORT_ARGS,
    open_page,
)
from tests.support.family_deck import CHOSEN, FACE, KINDS, PICTURE
from tests.support.measured_font import Measured, measured_font

FONT_FILES = {
    "Knewave": Measured("knewave-400.json", 1169, 385),
    "Baloo 2": Measured("baloo-2-700.json", 1078, 524),
    "Big Shoulders Display": Measured("big-shoulders-display-900.json", 984, 213),
    "Familjen Grotesk": Measured("familjen-grotesk-600.json", 1025, 225),
    "League Gothic": Measured("league-gothic-400.json", 968, 233),
    "Cabin": Measured("cabin-600.json", 965, 250),
    "Fraunces": Measured("fraunces-800.json", 978, 255),
    "Atkinson Hyperlegible": Measured("atkinson-hyperlegible-700.json", 950, 290),
    "Lilita One": Measured("lilita-one-400.json", 923, 220),
    "Gochi Hand": Measured("gochi-hand-400.json", 770, 410),
    "Barlow": Measured("barlow-700.json", 1000, 200),
    "Titan One": Measured("titan-one-400.json", 970, 175),
    "Six Caps": Measured("six-caps-400.json", 1105, 211),
    "Hanken Grotesk": Measured("hanken-grotesk-600.json", 891, 216),
}
"""The fonts of the families and the measures that stand in for them."""

_OUTSIDE = re.compile(r"^https?://")


def _sheet(name: str) -> str:
    font = base64.b64encode(measured_font(FONT_FILES[name])).decode()
    return (
        f"@font-face{{font-family:'{name}';font-weight:100 900;"
        f"src:url(data:font/ttf;base64,{font})}}"
    )


async def serve_fonts(page: Page, *, reachable: bool = True) -> None:
    """Answer for Google Fonts; no other address outside the machine is opened."""
    sheets = {font_address(name): _sheet(name) for name in FONT_FILES}

    async def answer(route: Route) -> None:
        sheet = sheets.get(route.request.url)
        if sheet is None or not reachable:
            await route.abort()
            return
        await route.fulfill(body=sheet, content_type="text/css")

    await page.route(_OUTSIDE, answer)


def put_pictures(folder: Path, color: str = "#7f8c9a") -> None:
    """A plain picture for every slide, and one for who signs."""
    (folder / "images").mkdir(parents=True, exist_ok=True)
    names = [PICTURE.format(number) for number in range(1, KINDS + 1)]
    (folder / CHOSEN).parent.mkdir(exist_ok=True)
    for name in (*names, FACE, CHOSEN):
        Image.new("RGB", (96, 64), color).save(folder / name, "JPEG")


@asynccontextmanager
async def family_page(
    html: str, folder: Path, config: ExportConfig, *, reachable: bool = True
) -> AsyncIterator[Page]:
    """The page as the export opens it, next to its pictures."""
    file = folder / "carousel.html"
    file.write_text(html, encoding="utf-8")
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(args=list(CHROMIUM_EXPORT_ARGS))
        try:
            page = await open_page(browser, config)
            await serve_fonts(page, reachable=reachable)
            await page.goto(f"file://{file}")
            yield page
        finally:
            await browser.close()


__all__ = ["FONT_FILES", "family_page", "put_pictures", "serve_fonts"]
