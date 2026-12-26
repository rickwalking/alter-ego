"""Type sizes and paddings of a Neon Shell slide on the 1080x1350 export canvas.

The exporter adds these rules before it takes the pictures, and the slide editor before
it shows a slide, so both show the same drawing. The clamps follow the width of the
page, which is ``EXPORT_PAGE_WIDTH`` in both.
"""

from __future__ import annotations

from pathlib import Path

EXPORT_PAGE_WIDTH, EXPORT_PAGE_HEIGHT = 1400, 1800

EXPORT_CANVAS_CSS = (Path(__file__).parent / "export_canvas.css").read_text(
    encoding="utf-8"
)

__all__ = ["EXPORT_CANVAS_CSS", "EXPORT_PAGE_HEIGHT", "EXPORT_PAGE_WIDTH"]
