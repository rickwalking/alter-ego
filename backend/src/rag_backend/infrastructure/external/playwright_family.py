"""Export checks of the design families: fonts, pictures, and where the texts lie.

A family sets its own type and is drawn at the size of the file, so none of the Neon
Shell overrides apply to it. A text says in ``data-room`` how tall it may be. Blocks are
compared as if nothing were tilted, since a tilt makes the box around a text larger than
the text; whether a line leaves the slide is judged with its tilt. ``data-unfit`` is on
a slide whose family found a text too long at its smallest size.
"""

from __future__ import annotations

from typing import TypedDict, cast

from playwright.async_api import Page

from rag_backend.domain.constants.playwright_geometry import (
    ERR_EXPORT_PREFLIGHT_FAILED,
    PREFLIGHT_SCALE_HD,
    PREFLIGHT_SCALE_STANDARD,
)
from rag_backend.domain.constants.visual_templates import FAMILY_TEMPLATES
from rag_backend.infrastructure.external.playwright_fonts import load_chosen_fonts
from rag_backend.infrastructure.external.playwright_geometry import (
    GeometryViolation,
    PlaywrightExportPreflightError,
    PreflightReport,
)
from rag_backend.infrastructure.logging import get_logger

logger = get_logger()

_SLIDES = ".ig-slide-inner"
_BLOCKS = f"{_SLIDES} [data-block]"

_CHECK_SCRIPT = """
async (selector) => {
  const found = [];
  const report = (code, slide_number, message) =>
    found.push({code, slide_number, message});
  const roots = [...document.querySelectorAll(selector)];
  if (!roots.length) report('layout_missing_region', null, 'No slide in the page');
  const straight = document.createElement('style');
  straight.textContent = '[data-block] { rotate: none !important; }';
  const linesOf = (block) => {
    const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
    const lines = [];
    while (walker.nextNode()) {
      const range = document.createRange();
      range.selectNodeContents(walker.currentNode);
      const slack = parseFloat(getComputedStyle(walker.currentNode.parentElement)
        .fontSize) / 4;
      for (const box of range.getClientRects()) lines.push({box, slack});
    }
    return lines;
  };
  for (const [index, root] of roots.entries()) {
    const number = index + 1;
    const area = root.getBoundingClientRect();
    const unit = area.width / 1080;
    const blocks = [...root.querySelectorAll('[data-block]')];
    const leaves = blocks.some((block) => linesOf(block).some(({box, slack}) =>
      box.top < area.top - slack * unit || box.bottom > area.bottom + slack * unit
      || box.left < area.left || box.right > area.right));
    if (leaves) report('layout_copy_overflow', number, 'A text leaves the slide');
    document.head.append(straight);
    const rects = blocks.map((block) => block.getBoundingClientRect());
    const tooTall = blocks.some((block, at) => block.dataset.room
      && rects[at].height / unit > Number(block.dataset.room) + 6);
    const tooWide = blocks.some((block) => [block, ...block.querySelectorAll('*')]
      .some((node) => node.clientWidth && node.scrollWidth > node.clientWidth + 2));
    if (root.hasAttribute('data-unfit') || tooTall || tooWide) {
      report('layout_copy_overflow', number, 'A text is larger than its room');
    }
    const crossed = rects.some((a, at) => rects.slice(at + 1).some((b) =>
      Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 6 * unit
      && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 6 * unit));
    if (crossed) report('layout_copy_overflow', number, 'Two texts overlap');
    straight.remove();
    for (const image of root.querySelectorAll('img')) {
      await image.decode().catch(() => {});
      if (!image.naturalWidth) {
        report('image_load_failed', number, 'A picture did not load');
      }
    }
  }
  return found;
}
"""


class _Found(TypedDict):
    code: str
    slide_number: int | None
    message: str


def draws(template: str) -> bool:
    """Whether ``template`` is a design family, checked by this module."""
    return template in FAMILY_TEMPLATES


async def run_family_preflight(page: Page, *, hd: bool = False) -> PreflightReport:
    """Raise ``PlaywrightExportPreflightError`` unless every slide can be captured.

    A font of the family that does not come raises ``FontsUnreachableError``.
    """
    await load_chosen_fonts(page, f"{_BLOCKS}, {_BLOCKS} *")
    raw = cast(list[_Found], await page.evaluate(_CHECK_SCRIPT, _SLIDES))
    violations = tuple(GeometryViolation(**each, blocking=True) for each in raw)
    report = PreflightReport(
        passed=not violations,
        scale=PREFLIGHT_SCALE_HD if hd else PREFLIGHT_SCALE_STANDARD,
        geometry_skipped=False,
        slide_reports=(),
        image_reports=(),
        violations=violations,
        warnings=(),
    )
    if violations:
        logger.warning(
            "export_preflight_failed",
            scale=report.scale,
            violation_codes=[item.code for item in violations],
            slides=[item.slide_number for item in violations],
        )
        raise PlaywrightExportPreflightError(ERR_EXPORT_PREFLIGHT_FAILED, report=report)
    return report


__all__ = ["draws", "run_family_preflight"]
