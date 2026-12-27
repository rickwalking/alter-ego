"""The new look in the exporter's browser, and the pictures the editor misses.

Needs it once per machine: ``uv run playwright install chromium-headless-shell``.

Gherkin: tests/features/full_picture_slides_ae0738.feature
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast
from uuid import uuid4

import pytest
from PIL import Image
from playwright.async_api import Browser, async_playwright

from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
    project_policy,
)
from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.css.export_canvas import (
    EXPORT_CANVAS_CSS,
)
from rag_backend.application.services.carousel_template.css.export_pov import (
    pov_export_css,
)
from rag_backend.application.services.carousel_template.html_template import (
    build_carousel_html,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models import CarouselProject
from tests.support.slide_editor_pages import Studio, companies, studio, workflow

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

DARK = {"primary": "#8b5cf6", "accent": "#f59e0b", "background": "#0a0e17"}
LIGHT = {"primary": "#1f3a5f", "accent": "#c2410c", "background": "#f8f6f0"}
PURPLE = {"primary": "#a855f7", "accent": "#a855f7", "background": "#0a0a14"}
SLIDE = ".ig-slide-inner"
SMALLEST, LARGE = 24, 38
READABLE, READABLE_LARGE = 4.5, 3.0
LONG_TITLE = "Quem revisa o código quando **cem agentes** escrevem juntos?"
SHORT_TEXT = "**Previsibilidade** é contrato, não favor."
LONG_TEXT = (
    "A equipe ganhou velocidade para escrever, mas a revisão continua feita por "
    "**pessoas**, uma mudança de cada vez, e a fila cresce toda semana."
)
POINT = {
    "icon_name": "target",
    "title": "Fila de revisão maior",
    "body": "Cada mudança ainda espera uma pessoa ler, entender e aprovar.",
}

_TEXTS = """(selector) => [...document.querySelectorAll(selector)].flatMap((slide, at) => {
  const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
  const frame = slide.getBoundingClientRect();
  const found = [];
  while (walker.nextNode()) {
    const text = walker.currentNode;
    if (!text.data.trim()) continue;
    const own = getComputedStyle(text.parentElement);
    const range = document.createRange();
    range.selectNodeContents(text);
    const box = range.getBoundingClientRect();
    if (!box.width) continue;
    found.push({slide: at, words: text.data.trim(), size: parseFloat(own.fontSize),
      color: own.color, box: [box.left - frame.left, box.top - frame.top,
        box.right - frame.left, box.bottom - frame.top]});
  }
  return found;
})"""
_NO_TEXT = (
    "*{color:transparent!important;-webkit-text-fill-color:transparent!important}"
)


@dataclass
class Text:
    """One text of a drawn slide, and what lies behind it."""

    words: str
    size: float
    contrast: float
    inside: bool


def _light(color: tuple[float, ...]) -> float:
    red, green, blue = (
        value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
        for value in (channel / 255 for channel in color[:3])
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(css_color: str, behind: Image.Image) -> float:
    """The lowest contrast of a text's colour with any point behind it."""
    *ink, alpha = [*(float(part) for part in re.findall(r"[\d.]+", css_color)), 1.0][:4]
    behind.thumbnail((80, 80), Image.Resampling.NEAREST)
    lowest = 21.0
    for _count, point in behind.getcolors(maxcolors=6400) or []:
        under = cast(tuple[int, ...], point)
        seen = tuple(
            i * alpha + u * (1 - alpha) for i, u in zip(ink, under, strict=True)
        )
        low, high = sorted((_light(seen), _light(under)))
        lowest = min(lowest, (high + 0.05) / (low + 0.05))
    return lowest


async def _texts(browser: Browser, page_file: Path) -> list[Text]:
    page = await browser.new_page(viewport={"width": 1400, "height": 1800})
    await page.route("https://**", lambda route: route.abort())
    await page.goto(page_file.as_uri())
    await page.add_style_tag(content=EXPORT_CANVAS_CSS + pov_export_css(hd=False))
    await page.evaluate("document.fonts.ready")
    found = await page.evaluate(_TEXTS, SLIDE)
    await page.add_style_tag(content=_NO_TEXT)
    pictures = [
        Image.open(io.BytesIO(await slide.screenshot())).convert("RGB")
        for slide in await page.locator(SLIDE).all()
    ]
    await page.close()
    texts = []
    for text in found:
        behind = pictures[text["slide"]]
        left, top, right, bottom = text["box"]
        inside = left >= 0 and top >= 0 and right <= 1081 and bottom <= 1351
        crop = behind.crop((
            max(0, int(left)),
            max(0, int(top)),
            min(behind.width, int(right)),
            min(behind.height, int(bottom)),
        ))
        texts.append(
            Text(text["words"], text["size"], _contrast(text["color"], crop), inside)
        )
    return texts


def _slide(number: int, kind: str) -> SlideDict:
    if kind == "intro":
        return SlideDict(
            number=str(number), type=kind, heading=LONG_TITLE, body=SHORT_TEXT
        )
    slide = SlideDict(number=str(number), type=kind, heading=LONG_TITLE, body=LONG_TEXT)
    if kind == "summary":
        slide["body"] = ""
        slide["summary_points"] = [POINT] * 3
    if kind == "closing":
        slide["features"] = [POINT] * 3
    return slide


def _stored(folder: Path, mode: str, count: int, theme: dict[str, str]) -> Path:
    project = CarouselProject(
        topic="Agentes de IA em paralelo e a revisão",
        audience="Pessoas que programam",
        niche="Agentes de IA",
        slide_count=count,
        presentation_policy_version=create_time_policy_version(mode),
        content_mode=mode,
        hook_asset_id=uuid4(),
        hook_asset_staged_path="images/slide_1.jpg",
    )
    deck = [
        _slide(slide.slide_number, slide.slide_type)
        for slide in project_policy(project).slides
    ]
    page = build_carousel_html(
        project, deck, theme, strategy_registry=bootstrap_strategies()
    )
    file = folder / "carousel.html"
    file.write_text(page)
    return file


# Scenario: Every text can be read over any picture
@pytest.mark.parametrize(
    "theme", [DARK, LIGHT, PURPLE], ids=["dark", "light", "purple"]
)
@pytest.mark.parametrize("picture", ["white", "black"])
@pytest.mark.parametrize(
    ("mode", "count"), [("news_analysis", 7), ("pov", 9), ("educational", 8)]
)
async def test_every_text_can_be_read(
    tmp_path: Path, theme: dict[str, str], picture: str, mode: str, count: int
) -> None:
    (tmp_path / "images").mkdir()
    for number in range(1, count):
        Image.new("RGB", (512, 768), picture).save(
            tmp_path / f"images/slide_{number}.jpg"
        )
    file = _stored(tmp_path, mode, count, theme)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        texts = await _texts(browser, file)
        await browser.close()
    assert len(texts) > count * 2
    assert [text for text in texts if text.size < SMALLEST - 0.01] == []
    assert [text for text in texts if not text.inside] == []
    assert [
        text
        for text in texts
        if text.contrast < (READABLE_LARGE if text.size >= LARGE else READABLE)
    ] == []


# Scenario: The title of a cover stays above the person
async def test_the_photo_is_untouched_below_the_title(tmp_path: Path) -> None:
    (tmp_path / "images").mkdir()
    for number in range(1, 9):
        Image.new("RGB", (512, 640), "white").save(
            tmp_path / f"images/slide_{number}.jpg", quality=100
        )
    file = _stored(tmp_path, "pov", 9, DARK)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page(viewport={"width": 1400, "height": 1800})
        await page.route("https://**", lambda route: route.abort())
        await page.goto(file.as_uri())
        await page.add_style_tag(content=EXPORT_CANVAS_CSS + pov_export_css(hd=False))
        picture = await page.locator(SLIDE).first.screenshot()
        await browser.close()
    cover = Image.open(io.BytesIO(picture)).convert("RGB")
    person = cover.crop((4, int(cover.height * 0.28), 1076, int(cover.height * 0.9)))
    assert min(low for low, _high in person.getextrema()) >= 245
    foot = cover.crop((420, int(cover.height * 0.9), 700, 1345))
    assert min(low for low, _high in foot.getextrema()) >= 245


# Scenario: A slide says that its picture is missing
async def test_the_editor_names_the_slides_without_a_picture(studio: Studio) -> None:
    page = await studio.page(None, finished=True)

    async def _missing() -> list[int]:
        drawn = await page.client.get(f"{page.url}/drawing/pt", headers=page.headers)
        assert drawn.status_code == 200, drawn.text
        return cast(list[int], drawn.json()["without_picture"])

    before = await _missing()
    assert before
    images = studio.folder / "images"
    images.mkdir(exist_ok=True)
    (images / f"slide_{before[0]}.jpg").write_bytes(b"picture")
    assert await _missing() == before[1:]
