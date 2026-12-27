"""The full-picture look: a picture on the whole slide, every text easy to read.

The rules come after the others and win over them, the export's own rules included,
because each one starts at the page's class. A deck without that class is drawn as
before. ``--px`` is one pixel of the 1080x1350 file: the page is twice as wide for the
2160x2700 one.

The shade belongs to the text: it starts just above the copy, so a short text leaves
most of the picture as it is.
"""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel_template.css.export_canvas import (
    EXPORT_PAGE_WIDTH,
)
from rag_backend.application.services.carousel_template.readable_color import (
    READABLE,
    READABLE_LARGE,
    ShadedPicture,
)
from rag_backend.application.services.carousel_template.theme_mode import (
    is_light_background,
)

FULL_PICTURE_CLASS = "full-picture"

_DARK_INK = "255,255,255"
_LIGHT_INK = "22,24,29"
_LIGHT_INK_HEX, _DARK_INK_HEX = "#16181d", "#ffffff"
_SHADE = 0.84
_HD_PAGE_WIDTH = EXPORT_PAGE_WIDTH * 2

_RULES = """
  .full-picture {{
    --px: 0.4px;
    --text-60: rgba({ink},0.88);
    --text-55: rgba({ink},0.84);
    --text-48: rgba({ink},0.84);
    --shade: color-mix(in srgb, var(--bg) {shade}%, transparent);
    --shade-foot: color-mix(in srgb, var(--bg) 92%, transparent);
    --title-accent: {title_accent};
    --text-accent: {text_accent};
    --number: {number};
  }}
  @media (min-width: {page}px) {{ .full-picture {{ --px: 1px; }} }}
  @media (min-width: {hd_page}px) {{ .full-picture {{ --px: 2px; }} }}

  .full-picture .slide-overlay {{ background: none; }}
  .full-picture .slide-presentation-copy {{
    position: relative;
    z-index: 0;
    overflow: visible;
  }}
  .full-picture .slide-presentation-copy::before {{
    content: "";
    position: absolute;
    z-index: -1;
    inset: calc(-170 * var(--px)) calc(-120 * var(--px)) calc(-400 * var(--px));
    background: linear-gradient(
      180deg, transparent 0, var(--shade) calc(170 * var(--px)), var(--shade-foot) 100%
    );
  }}
  .full-picture [data-layout="lower-third"]:not(
    :has(.creator-watermark, .s1-footer)
  ) {{
    padding-bottom: calc(88 * var(--px)) !important;
  }}

  .full-picture .pov-presentation {{
    justify-content: flex-end !important;
    padding-bottom: calc(150 * var(--px)) !important;
  }}
  .full-picture [data-layout="pov-hook"],
  .full-picture [data-layout="cover-card"] {{
    justify-content: flex-start !important;
  }}
  .full-picture [data-layout="pov-hook"] {{
    padding-top: calc(56 * var(--px)) !important;
  }}
  .full-picture .pov-hook-heading {{
    font-size: calc(var(--hook-size) * var(--px)) !important;
    max-width: none !important;
  }}
  .full-picture .pov-hook-sub {{
    font-size: calc(32 * var(--px)) !important;
    max-width: none !important;
    margin-top: calc(12 * var(--px)) !important;
  }}
  .full-picture [data-layout="pov-hook"] .slide-presentation-copy::before {{
    inset: calc(-120 * var(--px)) calc(-120 * var(--px)) calc(-80 * var(--px));
    background: linear-gradient(
      0deg, transparent 0, var(--shade) calc(80 * var(--px)), var(--shade) 100%
    );
  }}
  .full-picture .pov-hook-photo::after {{ content: none; }}
  .full-picture [data-layout="pov-hook"] .pov-footer > * {{
    padding: calc(8 * var(--px)) calc(16 * var(--px));
    border-radius: calc(8 * var(--px));
    background: var(--shade);
  }}
  .full-picture [data-layout="cover-card"] .slide-presentation-copy::before {{
    content: none;
  }}

  .full-picture .s1-title,
  .full-picture .cover-card-heading {{
    font-size: calc(72 * var(--px)) !important;
    line-height: 1.06 !important;
  }}
  .full-picture .s1-badge {{
    max-width: 100%;
    gap: calc(12 * var(--px));
    padding: calc(10 * var(--px)) calc(20 * var(--px));
    margin-bottom: calc(24 * var(--px));
    font-size: calc(24 * var(--px));
    letter-spacing: 0.06em;
    white-space: nowrap;
    color: var(--text);
    background: var(--bg);
    border-color: var(--primary);
  }}
  .full-picture .s1-badge-dot {{
    width: calc(12 * var(--px));
    height: calc(12 * var(--px));
    animation: none;
  }}
  .full-picture .s1-footer {{
    position: absolute;
    right: calc(40 * var(--px));
    bottom: calc(44 * var(--px));
    margin: 0;
    padding: 0;
    border: 0;
  }}
  .full-picture .slide-presentation:has(.s1-footer) {{
    padding-bottom: calc(116 * var(--px)) !important;
  }}
  .full-picture .s1-swipe {{
    color: var(--text);
    white-space: nowrap;
    animation: none;
  }}
  .full-picture .s1-footer .s1-swipe,
  .full-picture .pov-footer .s1-swipe {{ position: static; }}
  .full-picture .slide-hero-heading,
  .full-picture .slide-heading,
  .full-picture .s1-title {{ color: var(--text); }}
  .full-picture .s1-title strong,
  .full-picture .slide-heading strong,
  .full-picture .slide-hero-heading strong,
  .full-picture .pov-statement-heading strong,
  .full-picture .pov-hook-heading strong,
  .full-picture .cover-card-heading strong {{ color: var(--title-accent); }}
  .full-picture .slide-hero-body strong {{ color: var(--text-accent); }}
  .full-picture .slide-hero-number,
  .full-picture .slide-number {{ color: var(--number) !important; }}

  .full-picture .feature-icon,
  .full-picture .feature-icon svg {{
    width: calc(32 * var(--px));
    height: calc(32 * var(--px));
  }}

  .full-picture .creator-watermark-name {{
    font-size: calc(26 * var(--px)) !important;
  }}
  .full-picture .creator-watermark {{ background: var(--bg); }}
  .full-picture .creator-watermark-handle,
  .full-picture .pov-footer,
  .full-picture .pov-cta-website,
  .full-picture .cover-card-credit,
  .full-picture .stat-label,
  .full-picture .stat-detail,
  .full-picture .insight-attribution,
  .full-picture .feature-body,
  .full-picture .summary-item .summary-body {{
    font-size: calc(24 * var(--px)) !important;
    line-height: 1.35;
  }}
  .full-picture .closing-website {{
    background: color-mix(in srgb, var(--primary) 65%, black);
  }}
  .full-picture .feature-item,
  .full-picture .stat-card {{ background: var(--item-bg); }}
"""


def full_picture_css(theme: Mapping[str, str]) -> str:
    """The rules of the look for this palette."""
    light = is_light_background(theme["background"])
    picture = ShadedPicture(
        theme["background"], _SHADE, _LIGHT_INK_HEX if light else _DARK_INK_HEX
    )
    return _RULES.format(
        ink=_LIGHT_INK if light else _DARK_INK,
        page=EXPORT_PAGE_WIDTH,
        hd_page=_HD_PAGE_WIDTH,
        shade=round(_SHADE * 100),
        title_accent=picture.readable(theme["accent"], READABLE_LARGE),
        text_accent=picture.readable(theme["accent"], READABLE),
        number=picture.readable(theme["primary"], READABLE),
    )


__all__ = ["FULL_PICTURE_CLASS", "full_picture_css"]
