"""The colours a person gave the parts of a slide, in the names each template uses."""

from __future__ import annotations

from rag_backend.application.services.carousel_template.readable_color import (
    best_ink,
    faded,
)
from rag_backend.domain.models.slide_look import Colors, SlideLook

BOXES = (".feature-item", ".summary-item", ".stat-card")
"""What the picture template draws under the items of a list."""

ICONS = (".feature-icon", ".summary-icon")
ON_ACCENT = (
    ".closing-website",
    ".cta-btn.primary",
    ".pov-check-icon",
    ".quote-avatar",
)
"""What the picture template writes on the accent colour itself."""

_STRONG, _SOFT, _FAINT = 88, 84, 8
_DIM, _GLOW = 15, 8

PAPER_RULES = """
[data-colored] .label .paper,
[data-colored][data-composition="checklist"] .paper{fill:var(--boxes,var(--etiqueta))}
[data-colored] svg .label .hand{fill:var(--on-boxes,var(--mata))}
[data-colored] svg .label .line,
[data-colored] svg .box{stroke:var(--on-boxes,var(--mata))}
[data-colored] svg .label .field{fill:var(--on-boxes,var(--goiaba-texto))}
[data-colored][data-composition="checklist"] .points{color:var(--on-boxes,var(--mata))}
"""
"""What the paper template needs besides, only on a page with a coloured slide.

What is written on paper keeps a colour that can be read there.
"""


def _set(names: tuple[str, ...], color: str | None) -> dict[str, str]:
    return {} if color is None else dict.fromkeys(names, color)


def neon_names(colors: Colors) -> dict[str, str]:
    """The names of the picture template's palette that change."""
    names = _set(
        ("--accent", "--title-accent", "--text-accent", "--primary", "--number"),
        colors.accent,
    )
    if colors.accent is not None:
        names["--primary-dim"] = faded(colors.accent, _DIM)
        names["--primary-glow"] = faded(colors.accent, _GLOW)
        names["--accent-dim"] = faded(colors.accent, _DIM)
    if colors.text is not None:
        names["--text"] = colors.text
        names["--text-60"] = faded(colors.text, _STRONG)
        names["--text-55"] = names["--text-48"] = faded(colors.text, _SOFT)
        names["--text-06"] = faded(colors.text, _FAINT)
    boxes = ("--item-bg", "--card-bg-1", "--card-bg-2")
    return names | _set(boxes, colors.boxes)


def paper_names(colors: Colors) -> dict[str, str]:
    """The names of the paper template's palette that change."""
    names = (
        _set(("--ground",), colors.ground)
        | _set(("--ink",), colors.text)
        | _set(("--goiaba-funda",), colors.accent)
        | _set(("--boxes",), colors.boxes)
    )
    if colors.boxes is not None:
        names["--on-boxes"] = best_ink([colors.boxes])
    return names


def paper_attributes(look: SlideLook | None) -> str:
    """The attributes of a coloured slide of the paper template; none for another."""
    names = paper_names(look.colors) if look and look.colors else {}
    if not names:
        return " data-colored" if look and look.parts else ""
    style = ";".join(f"{name}:{value}" for name, value in names.items())
    return f' data-colored style="{style}"'


__all__ = [
    "BOXES",
    "ICONS",
    "ON_ACCENT",
    "PAPER_RULES",
    "neon_names",
    "paper_attributes",
    "paper_names",
]
