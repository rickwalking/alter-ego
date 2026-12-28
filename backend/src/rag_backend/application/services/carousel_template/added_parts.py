"""Draw the texts a person added to a slide, over any template.

Each lies on the slide by itself, at the place it was put, with or without an icon in
front. Its rules are among those of the moved parts, so the checks of a template do not
see it: like a part that was moved, it is judged by where it lies.
"""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel_template.helpers import _render_inline
from rag_backend.application.services.carousel_template.icon_registry import (
    render_structured_item_icon,
)
from rag_backend.application.services.carousel_template.moved_parts import ADDED_EDGE
from rag_backend.application.services.carousel_template.text_marks import mark_factor
from rag_backend.domain.slide_additions import ADDED_KEY, added_texts

_FAR_EDGE = 54
_TEXT_SIZE, _ICON_SIZE = 44, 52
_RULES = f"""
  .added-item {{
    display: none; position: absolute; z-index: 6; align-items: flex-start;
    left: calc({ADDED_EDGE} * var(--px, 1px)); top: calc({ADDED_EDGE} * var(--px, 1px));
    right: calc({_FAR_EDGE} * var(--px, 1px)); width: fit-content;
    gap: calc(18 * var(--px, 1px)); font-weight: 600; line-height: 1.25;
    text-align: left;
  }}
  .added-text {{ min-width: 0; font-size: calc({_TEXT_SIZE} * var(--px, 1px)); }}
  .added-icon {{ flex: none; color: var(--accent, var(--goiaba-funda, currentColor)); }}
  .added-icon svg {{ display: block; width: 100%; height: 100%; }}
"""


def _icon(item: Mapping[str, object], factor: float) -> str:
    drawing = render_structured_item_icon(item)
    if not drawing:
        return ""
    size = f"calc({_ICON_SIZE * factor:.1f} * var(--px, 1px))"
    return (
        f'<span class="added-icon" style="width:{size};height:{size}">{drawing}</span>'
    )


def _item(at: int, item: Mapping[str, object], *, sized: bool) -> str:
    text = str(item.get("title") or "")
    factor = mark_factor(text)
    size = f"calc({_TEXT_SIZE * factor:.1f} * var(--px, 1px))"
    own = f' style="font-size:{size}"' if sized and factor != 1 else ""
    return (
        f'<div class="added-item" data-added="{at}">{_icon(item, factor)}'
        f'<div class="added-text"{own}>{_render_inline(text)}</div></div>'
    )


def added_markup(slide: Mapping[str, object], *, sized: bool = False) -> str:
    """The added texts of a slide; nothing for a slide without one.

    With ``sized`` they are drawn at the size a person chose, for a template that sizes
    its texts itself.
    """
    items = [
        _item(at, item, sized=sized) for at, item in added_texts(slide.get(ADDED_KEY))
    ]
    return f"<style>{_RULES}</style>{''.join(items)}" if items else ""


__all__ = ["added_markup"]
