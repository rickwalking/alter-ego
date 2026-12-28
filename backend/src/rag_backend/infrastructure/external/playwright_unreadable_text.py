"""Find the texts that cannot be read over what lies behind them.

A template keeps its own texts readable. A person can choose another background, shade
or colour, so those slides are looked at as they are drawn: each text is hidden, and its
colour is compared with every point the page shows in its place. Where the background
cannot be a picture, only texts a person coloured are looked at, or all of a slide whose
colours they changed or that they moved; what is written on a drawing takes black or
white by itself. A text they moved must also lie on the slide and beside the others.
"""

from __future__ import annotations

import asyncio
import io
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import TypedDict, cast

from PIL import Image
from playwright.async_api import Page, async_playwright

from rag_backend.application.services.carousel_template.readable_color import (
    contrast_of,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external.export_lock import export_slot
from rag_backend.infrastructure.external.playwright_clipped_text import (
    FindFile,
    open_with_files,
)
from rag_backend.infrastructure.external.playwright_etiqueta import (
    ETIQUETA_SLIDE_SELECTOR,
)
from rag_backend.infrastructure.external.playwright_export import (
    CHROMIUM_EXPORT_ARGS,
    lay_out,
    open_page,
)
from rag_backend.infrastructure.external.playwright_moved_parts import misplaced_slides

_NEON_SLIDE_SELECTOR = ".ig-slide-inner"
_SMALL_TEXT, _LARGE_TEXT = 4.5, 3.0
_LARGE_SIZE, _LARGE_BOLD_SIZE, _BOLD_WEIGHT = 66, 52, 700
"""About 24 and 18.66 px on a phone, where a slide is about a third as wide."""

_UNREADABLE_SHARE = 0.08
"""How much of a text's place may be too close to its colour: a few bright points in a
picture do not hide a word."""

_SAMPLE = (48, 16)
_NUMBER = re.compile(r"[\d.]+")

_LINES_SCRIPT = """
([selector, readWhole]) => [...document.querySelectorAll(selector)].map((slide, at) => {
  const everyText = readWhole.includes(at + 1);
  const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
  const origin = slide.getBoundingClientRect();
  const recoloured = slide.matches('[data-colored]');
  const lines = [];
  const coloured = (node) => {
    const whole = node.closest('slide-text');
    for (let at = whole && node; at; at = at === whole ? null : at.parentElement) {
      if (at.style.color || at.style.getPropertyValue('--moved')) return true;
    }
    return false;
  };
  while (walker.nextNode()) {
    const text = walker.currentNode;
    const own = getComputedStyle(text.parentElement);
    if (!everyText && !recoloured && !coloured(text.parentElement)) continue;
    if (!text.data.trim() || own.visibility === 'hidden'
        || text.parentElement.closest('.slide-footer, .s1-footer, svg, .foot, '
          + '.creator-watermark, .slide-hero-number')) continue;
    const range = document.createRange();
    range.selectNodeContents(text);
    for (const box of range.getClientRects()) {
      if (box.width < 2 || box.height < 2) continue;
      lines.push({
        color: own.color, size: parseFloat(own.fontSize), weight: +own.fontWeight,
        box: [box.left - origin.left, box.top - origin.top,
              box.right - origin.left, box.bottom - origin.top],
      });
    }
  }
  return lines;
})
"""
_WITHOUT_TEXT = (
    "*, *::before, *::after { color: transparent !important;"
    " -webkit-text-fill-color: transparent !important; text-shadow: none !important; }"
)


class _Line(TypedDict):
    color: str
    size: float
    weight: int
    box: list[float]


@dataclass(frozen=True)
class StyledPage:
    """A page to look at, and the slides of it with other colours or moved parts.

    Of a slide with only moved parts, only those are read.
    """

    html: str
    recolored: Collection[int]
    moved: Collection[int]
    config: ExportConfig

    @property
    def slides(self) -> frozenset[int]:
        """Every slide to look at."""
        return frozenset(self.recolored) | frozenset(self.moved)


@dataclass(frozen=True)
class Findings:
    """What is wrong with the slides a person styled."""

    unreadable: frozenset[int] = frozenset()
    misplaced: frozenset[int] = frozenset()


def _needed(line: _Line) -> float:
    bold = line["weight"] >= _BOLD_WEIGHT and line["size"] >= _LARGE_BOLD_SIZE
    return _LARGE_TEXT if bold or line["size"] >= _LARGE_SIZE else _SMALL_TEXT


def _seen(color: Sequence[float], behind: Sequence[int]) -> str:
    """The colour of the text where it lies over ``behind``."""
    red, green, blue, *alpha = color
    share = alpha[0] if alpha else 1.0
    mixed = (
        round(own * share + under * (1 - share))
        for own, under in zip((red, green, blue), behind, strict=True)
    )
    return f"#{bytes(mixed).hex()}"


def _hard_to_read(line: _Line, picture: Image.Image) -> bool:
    """Whether too much of what lies behind the line is close to its colour."""
    left, top, right, bottom = line["box"]
    place = (
        max(0, int(left)),
        max(0, int(top)),
        min(picture.width, int(right)),
        min(picture.height, int(bottom)),
    )
    if place[0] >= place[2] or place[1] >= place[3]:
        return False
    behind = picture.crop(place).resize(_SAMPLE, Image.Resampling.BOX)
    color = [float(each) for each in _NUMBER.findall(line["color"])]
    points = behind.getcolors(_SAMPLE[0] * _SAMPLE[1]) or []
    low = 0
    for count, point in points:
        under = cast(tuple[int, int, int], point)
        if contrast_of(_seen(color, under), f"#{bytes(under).hex()}") < _needed(line):
            low += count
    return low > _UNREADABLE_SHARE * _SAMPLE[0] * _SAMPLE[1]


def _is_unreadable(lines: Sequence[_Line], shot: bytes) -> bool:
    picture = Image.open(io.BytesIO(shot)).convert("RGB")
    return any(_hard_to_read(line, picture) for line in lines)


async def _judged(page: Page, styled: StyledPage, selector: str) -> frozenset[int]:
    whole = [] if selector == ETIQUETA_SLIDE_SELECTOR else sorted(styled.recolored)
    found_lines = await page.evaluate(_LINES_SCRIPT, [selector, whole])
    lines = cast(list[list[_Line]], found_lines)
    await page.add_style_tag(content=_WITHOUT_TEXT)
    found = set()
    for number in sorted(styled.slides):
        if number > len(lines):
            continue
        shot = await page.locator(selector).nth(number - 1).screenshot()
        if await asyncio.to_thread(_is_unreadable, lines[number - 1], shot):
            found.add(number)
    return frozenset(found)


async def styled_slides(styled: StyledPage, find_file: FindFile) -> Findings:
    """The styled slides with a text that cannot be read or lies in the way."""
    if not styled.slides:
        return Findings()
    etiqueta = styled.config.template == TEMPLATE_ETIQUETA
    selector = ETIQUETA_SLIDE_SELECTOR if etiqueta else _NEON_SLIDE_SELECTOR
    async with export_slot(), async_playwright() as playwright:
        browser = await playwright.chromium.launch(args=list(CHROMIUM_EXPORT_ARGS))
        try:
            page = await open_page(browser, styled.config)
            await open_with_files(page, styled.html, find_file)
            await lay_out(page, styled.config)
            misplaced = await misplaced_slides(page, selector)
            return Findings(
                unreadable=await _judged(page, styled, selector),
                misplaced=misplaced & styled.slides,
            )
        finally:
            await browser.close()


__all__ = ["Findings", "StyledPage", "styled_slides"]
