"""Look at a page without the moves a person made, and at where the moved parts lie."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast

from playwright.async_api import Page

from rag_backend.application.services.carousel_template.moved_parts import (
    MOVES_ATTRIBUTE,
)

_EDGE = 0.02
"""How close to the side of the slide a text may be moved, as a share of its width."""

_COVERED = 0.1
"""How much of the letters of a line another one may reach into."""

_ABOVE, _BELOW = 0.17, 0.1
"""The empty share of a line over and under its letters."""

_SWITCH_SCRIPT = f"""
({{off}}) => {{
  for (const each of document.querySelectorAll('style[{MOVES_ATTRIBUTE}]')) {{
    each.disabled = off;
  }}
}}
"""

_MISPLACED_SCRIPT = f"""
(selector) => {{
  const moves = [...document.querySelectorAll('style[{MOVES_ATTRIBUTE}]')];
  if (!moves.length) return [];
  const slides = [...document.querySelectorAll(selector)];
  const seen = slides.map((slide) => {{
    const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
    const texts = [];
    while (walker.nextNode()) {{
      const text = walker.currentNode;
      const own = getComputedStyle(text.parentElement);
      if (text.data.trim() && own.visibility !== 'hidden') texts.push(text);
    }}
    return texts;
  }});
  const linesOf = (text) => {{
    const range = document.createRange();
    range.selectNodeContents(text);
    return [...range.getClientRects()].filter((box) => box.width && box.height)
      .map(({{ left, right, top, bottom, height }}) => ({{
        left, right, top: top + height * {_ABOVE}, bottom: bottom - height * {_BELOW},
        height: height * (1 - {_ABOVE} - {_BELOW}),
      }}));
  }};
  const look = (off) => {{
    moves.forEach((each) => {{ each.disabled = off; }});
    return seen.map((texts) => texts.map(linesOf));
  }};
  const meet = (one, other) => one.some((a) => other.some((b) => {{
    const across = Math.min(a.right, b.right) - Math.max(a.left, b.left);
    const down = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    return across > 2 && down > Math.min(a.height, b.height) * {_COVERED};
  }}));
  const before = look(true);
  const after = look(false);
  return slides.flatMap((slide, index) => {{
    const was = before[index];
    const is = after[index];
    const area = slide.getBoundingClientRect();
    const edge = area.width * {_EDGE};
    const moved = is.map((lines, at) => lines.some((line, n) => {{
      const old = was[at][n];
      return !old || Math.abs(old.left - line.left) + Math.abs(old.top - line.top) > 1;
    }}));
    const wrong = is.some((lines, at) => moved[at] && (
      lines.some((line) => line.left < area.left + edge
        || line.right > area.right - edge || line.top < area.top + edge
        || line.bottom > area.bottom - edge)
      || is.some((others, other) => other !== at && meet(lines, others)
        && !meet(was[at], was[other]))));
    return wrong ? [index + 1] : [];
  }});
}}
"""


@asynccontextmanager
async def without_moves(page: Page) -> AsyncIterator[None]:
    """The page as the template made it, while the template's checks look at it."""
    await page.evaluate(_SWITCH_SCRIPT, {"off": True})
    try:
        yield
    finally:
        await page.evaluate(_SWITCH_SCRIPT, {"off": False})


async def misplaced_slides(page: Page, selector: str) -> frozenset[int]:
    """The slides, from 1, where a moved text leaves the slide or covers another."""
    found = await page.evaluate(_MISPLACED_SCRIPT, selector)
    return frozenset(cast(list[int], found))


__all__ = ["misplaced_slides", "without_moves"]
