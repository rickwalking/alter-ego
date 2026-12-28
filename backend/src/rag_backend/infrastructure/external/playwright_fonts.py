"""Wait for the fonts a person chose, and stop when one does not come.

A browser that cannot load a font draws the text in another one and says nothing.
"""

from __future__ import annotations

from typing import cast

from playwright.async_api import Page
from playwright.async_api import TimeoutError as PageTimeoutError

from rag_backend.domain.constants.playwright_geometry import FONT_READY_TIMEOUT_MS
from rag_backend.domain.slide_fonts import FontsUnreachableError
from rag_backend.infrastructure.logging import get_logger

logger = get_logger()

_LOAD_SCRIPT = """
async (timeoutMs) => {
  const first = (node) => getComputedStyle(node).fontFamily.split(',')[0].trim();
  const wanted = new Map();
  for (const text of document.querySelectorAll('slide-text[style*="font-family"]')) {
    const family = first(text);
    for (const node of [text, ...text.querySelectorAll('*')]) {
      if (first(node) !== family) continue;
      const own = getComputedStyle(node);
      const face = `${own.fontStyle} ${own.fontWeight} 16px ${family}`;
      wanted.set(face, `${wanted.get(face) ?? 'A'}${node.textContent}`);
    }
  }
  const late = new Promise((done) => setTimeout(() => done([]), timeoutMs));
  const missing = [];
  await Promise.all([...wanted].map(async ([face, text]) => {
    const loaded = await Promise.race([document.fonts.load(face, text), late])
      .catch(() => []);
    if (!loaded.length) missing.push(face);
  }));
  await document.fonts.ready;
  return missing;
}
"""


async def open_address(page: Page, address: str) -> None:
    """Open a page; only its fonts come from outside, so only they can keep it waiting."""
    try:
        await page.goto(address)
    except PageTimeoutError as late:
        logger.warning("slide_fonts_late")
        raise FontsUnreachableError from late


async def load_chosen_fonts(page: Page) -> None:
    """Load every chosen font in the weights and letters its texts need."""
    missing = cast(list[str], await page.evaluate(_LOAD_SCRIPT, FONT_READY_TIMEOUT_MS))
    if missing:
        logger.warning("slide_fonts_missing", fonts=missing)
        raise FontsUnreachableError


__all__ = ["load_chosen_fonts", "open_address"]
