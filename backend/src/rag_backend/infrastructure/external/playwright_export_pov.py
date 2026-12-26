"""The page script that adds the "Ponto de Vista" export rules."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.css.export_pov import (
    pov_export_css,
)

_INJECTION_TEMPLATE = (
    "const s = document.createElement('style');"
    "s.id = 'playwright-export-pov';"
    "s.textContent = {css};"
    "document.head.appendChild(s);"
)


def pov_export_injection(*, hd: bool) -> str:
    """JavaScript that appends the POV export rules to the page."""
    css = pov_export_css(hd=hd)
    escaped = css.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    return _INJECTION_TEMPLATE.format(css=f"`{escaped}`")


__all__ = ["pov_export_css", "pov_export_injection"]
