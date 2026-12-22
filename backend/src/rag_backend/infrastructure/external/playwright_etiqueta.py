"""Export checks of the ``etiqueta`` template: fonts, assets, copy and label bounds.

The template sets its own type and scales itself for HD, so none of the Neon Shell
overrides apply to it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TypedDict, cast

from playwright.async_api import Page

from rag_backend.domain.constants.playwright_geometry import (
    ERR_EXPORT_PREFLIGHT_FAILED,
    FONT_READY_TIMEOUT_MS,
    PREFLIGHT_SCALE_HD,
    PREFLIGHT_SCALE_STANDARD,
)
from rag_backend.domain.constants.visual_templates import (
    ETIQUETA_HAND_FAMILY,
    ETIQUETA_TYPE_FAMILY,
)
from rag_backend.infrastructure.external.playwright_geometry import (
    GeometryViolation,
    PlaywrightExportPreflightError,
    PreflightReport,
)
from rag_backend.infrastructure.external.playwright_slop import find_visual_slop
from rag_backend.infrastructure.logging import get_logger

logger = get_logger()

ETIQUETA_SLIDE_SELECTOR = "[data-etiqueta-slide]"

_CHECK_SCRIPT = """
async ({families, timeoutMs, slides}) => {
  const found = [];
  const report = (code, slide_number, message) =>
    found.push({code, slide_number, message});
  const faces = [...document.fonts];
  const wait = new Promise((done) => setTimeout(done, timeoutMs));
  const load = Promise.allSettled(faces.map((face) => face.load()));
  await Promise.race([load, wait]);
  const name = (face) => face.family.replace(/["']/g, '');
  for (const family of families) {
    const loaded = faces.some((f) => name(f) === family && f.status === 'loaded');
    if (!loaded) report('font_unavailable', null, `Font not loaded: ${family}`);
  }
  if (found.length) return found;
  await document.fonts.ready;
  const roots = [...document.querySelectorAll(slides)];
  if (!roots.length) report('layout_missing_region', null, 'No slide in the page');
  for (const root of roots) {
    const number = Number(root.dataset.etiquetaSlide);
    const area = root.getBoundingClientRect();
    const unit = area.width / 1080;
    const foot = root.querySelector('[data-foot]');
    const limit = foot.getBoundingClientRect().top - 16 * unit;
    const blocks = [...root.querySelectorAll('[data-copy], [data-points] > li')];
    for (const block of blocks) {
      const box = block.getBoundingClientRect();
      const inside = box.top >= area.top + 40 * unit && box.bottom <= limit
        && box.left >= area.left + 40 * unit && box.right <= area.right - 40 * unit;
      const wide = [block, ...block.querySelectorAll('*')]
        .some((node) => node.scrollWidth > node.clientWidth + 2 && node.clientWidth);
      const tall = block.dataset.room
        && block.offsetHeight > Number(block.dataset.room) + 6;
      if (!inside || wide || tall) {
        report('layout_copy_overflow', number, 'Copy leaves its area');
      }
    }
    const rects = blocks.map((block) => block.getBoundingClientRect());
    const crossed = rects.some((a, i) => rects.slice(i + 1).some((b) =>
      a.bottom > b.top + 4 * unit && b.bottom > a.top + 4 * unit));
    if (crossed) report('layout_copy_overflow', number, 'Copy blocks overlap');
    const art = root.querySelector('[data-art]');
    const copy = root.querySelector('[data-copy]').getBoundingClientRect();
    if (art) {
      const drawn = art.getBoundingClientRect();
      const over = Math.min(drawn.bottom, copy.bottom) - Math.max(drawn.top, copy.top);
      if (over > 12 * unit) {
        report('layout_copy_overflow', number, 'The drawing reaches the copy');
      }
    }
    const footer = foot.getBoundingClientRect();
    const spill = [...foot.children].some((node) =>
      node.getBoundingClientRect().right > footer.right + 1);
    if (spill || footer.height > 70 * unit) {
      report('layout_footer_out_of_bounds', number, 'The footer does not fit');
    }
    for (const text of root.querySelectorAll('text[data-fit]')) {
      if (text.getComputedTextLength() > Number(text.dataset.fit) + 1) {
        report('layout_copy_overflow', number, `Label too long: ${text.textContent}`);
      }
    }
    for (const image of root.querySelectorAll('img')) {
      await image.decode().catch(() => {});
      if (!image.naturalWidth) {
        report('image_load_failed', number, 'The mark did not load');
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


async def run_etiqueta_preflight(
    page: Page, *, hd: bool = False, slop_colors: Sequence[str] = ()
) -> PreflightReport:
    """Raise ``PlaywrightExportPreflightError`` unless every slide can be captured.

    With ``slop_colors``, the profile's own, generic visual patterns stop it too.
    """
    raw = await page.evaluate(
        _CHECK_SCRIPT,
        {
            "families": [ETIQUETA_TYPE_FAMILY, ETIQUETA_HAND_FAMILY],
            "timeoutMs": FONT_READY_TIMEOUT_MS,
            "slides": ETIQUETA_SLIDE_SELECTOR,
        },
    )
    violations = [
        GeometryViolation(
            code=item["code"],
            slide_number=item["slide_number"],
            message=item["message"],
            blocking=True,
        )
        for item in cast(list[_Found], raw)
    ]
    if slop_colors:
        found = await find_visual_slop(page, ETIQUETA_SLIDE_SELECTOR, slop_colors)
        violations.extend(found)
    report = PreflightReport(
        passed=not violations,
        scale=PREFLIGHT_SCALE_HD if hd else PREFLIGHT_SCALE_STANDARD,
        geometry_skipped=False,
        slide_reports=(),
        image_reports=(),
        violations=tuple(violations),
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


__all__ = ["ETIQUETA_SLIDE_SELECTOR", "run_etiqueta_preflight"]
