"""Find the texts a slide cuts off.

The export's layout checks cover the slides with a layout contract. A larger text can
also run out of a card of any other slide, where the picture would show half a line.

The box of a line is taller than its letters, by more than a quarter of the size in some
fonts. A drawing sets its letters by their foot and not by that box, so a very large
number would seem to leave a slide it is well inside of: there the letters are measured.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import cast
from urllib.parse import unquote, urlsplit

from playwright.async_api import Page, Route

from rag_backend.infrastructure.external.playwright_fonts import open_address

FindFile = Callable[[str], Path | None]
_ORIGIN = "http://slides.invalid/"

_CLIPPED_SLIDES_SCRIPT = """
(selector) => {
  const brush = document.createElement('canvas').getContext('2d');
  const drawnLetters = (text, own, box) => {
    const drawing = text.parentElement;
    if (!(drawing instanceof SVGTextContentElement)) return box;
    brush.font = `${own.fontStyle} ${own.fontWeight} ${own.fontSize} ${own.fontFamily}`;
    const letters = brush.measureText(text.data.trim());
    const matrix = drawing.getScreenCTM();
    const foot = drawing.getStartPositionOfChar(0).matrixTransform(matrix).y;
    const scale = Math.hypot(matrix.c, matrix.d);
    return {
      left: box.left, right: box.right, width: box.width,
      top: foot - letters.actualBoundingBoxAscent * scale,
      bottom: foot + letters.actualBoundingBoxDescent * scale,
    };
  };
  const clippedBy = (text, slide) => {
    const own = getComputedStyle(text.parentElement);
    if (own.visibility === 'hidden') return false;
    const range = document.createRange();
    range.selectNodeContents(text);
    const drawn = drawnLetters(text, own, range.getBoundingClientRect());
    if (!drawn.width) return false;
    const isDrawing = text.parentElement instanceof SVGTextContentElement;
    const leading = isDrawing ? 2 : parseFloat(own.fontSize) / 4;
    const outside = (box) =>
      drawn.top < box.top - leading || drawn.bottom > box.bottom + leading
      || drawn.left < box.left - leading || drawn.right > box.right + leading;
    for (let each = text.parentElement; each && each !== slide;
         each = each.parentElement) {
      if (getComputedStyle(each).overflow !== 'visible'
          && outside(each.getBoundingClientRect())) return true;
    }
    return outside(slide.getBoundingClientRect());
  };
  return [...document.querySelectorAll(selector)].flatMap((slide, index) => {
    const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const text = walker.currentNode;
      if (text.data.trim() && clippedBy(text, slide)) return [index + 1];
    }
    return [];
  });
}
"""


async def open_with_files(page: Page, html: str, find_file: FindFile) -> None:
    """Open ``html`` with its own files, without writing any of them to disk.

    A file is found by its name alone: the version in its address is not part of it.
    """

    async def answer(route: Route) -> None:
        name = unquote(urlsplit(route.request.url).path.removeprefix("/"))
        if not name:
            await route.fulfill(body=html, content_type="text/html; charset=utf-8")
            return
        found = find_file(name)
        if found is None:
            await route.abort()
            return
        await route.fulfill(path=found)

    await page.route(f"{_ORIGIN}**", answer)
    await open_address(page, _ORIGIN)


async def clipped_slides(page: Page, selector: str) -> frozenset[int]:
    """The slides of ``selector``, from 1, with a text cut off by a box around it."""
    found = await page.evaluate(_CLIPPED_SLIDES_SCRIPT, selector)
    return frozenset(cast(list[int], found))


__all__ = ["FindFile", "clipped_slides", "open_with_files"]
