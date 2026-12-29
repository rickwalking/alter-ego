"""Draw the source a slide names, under its text, over any template with a picture."""

from __future__ import annotations

import re
from collections.abc import Mapping

from rag_backend.application.services.carousel_template.css.export_canvas import (
    EXPORT_PAGE_WIDTH,
)
from rag_backend.application.services.carousel_template.helpers import _render_inline
from rag_backend.domain.citations import SOURCE_LINE_KEY
from rag_backend.domain.constants import LANGUAGE_EN

SOURCE_CLASS = "slide-source"
_LEAD, _LEAD_EN = "Fonte:", "Source:"
_COPY_START = re.compile(r'<div class="slide-presentation-copy[^"]*">')
_RULES = f"""
  .{SOURCE_CLASS} {{
    --px: 0.4px; order: 1; margin-top: calc(18 * var(--px));
    font-size: calc(24 * var(--px)); font-weight: 500; line-height: 1.3;
    color: var(--text-60);
  }}
  @media (min-width: {EXPORT_PAGE_WIDTH}px) {{ .{SOURCE_CLASS} {{ --px: 1px; }} }}
  @media (min-width: {EXPORT_PAGE_WIDTH * 2}px) {{ .{SOURCE_CLASS} {{ --px: 2px; }} }}
"""


def with_source_line(inner: str, slide: Mapping[str, object], language: str) -> str:
    """The slide's markup with the name of its source; unchanged without one.

    The copy is a column, and the line is placed last in it whatever the layout draws.
    """
    name = str(slide.get(SOURCE_LINE_KEY) or "")
    if not name:
        return inner
    lead = _LEAD_EN if language == LANGUAGE_EN else _LEAD
    line = (
        f"<style>{_RULES}</style>"
        f'<div class="{SOURCE_CLASS}">{lead} {_render_inline(name)}</div>'
    )
    return _COPY_START.sub(lambda found: f"{found[0]}\n      {line}", inner, count=1)


__all__ = ["SOURCE_CLASS", "with_source_line"]
