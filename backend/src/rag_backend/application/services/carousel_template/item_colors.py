"""The colours of one item of a slide, over those of the slide and of its template."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from rag_backend.application.services.carousel_template.moved_parts import (
    added_item,
    item_of,
    paper_item,
    picture_part,
)
from rag_backend.application.services.carousel_template.readable_color import (
    best_ink,
    faded,
)
from rag_backend.application.services.carousel_template.slide_colors import (
    BOXES,
    ICONS,
    ON_ACCENT,
    neon_names,
    paper_names,
)
from rag_backend.domain.models.slide_look import Colors, PartColors
from rag_backend.domain.slide_additions import ADDED_KEY

_EDGE = 30


def _rule(name: str, targets: Sequence[str], rules: Mapping[str, str]) -> str:
    """One rule for ``targets`` of the slide ``name``; nothing without rules."""
    if not rules:
        return ""
    body = " ".join(f"{key}: {value};" for key, value in rules.items())
    return f"{', '.join(f'{name} {each}' for each in targets)} {{ {body} }}\n"


def _whole(own: PartColors) -> Colors:
    return Colors(accent=own.accent, boxes=own.boxes)


def _added(name: str, at: int, own: PartColors) -> str:
    """An added text, which gets a box of its own when it has a colour for one."""
    rules = {}
    if own.accent is not None:
        rules = {"--accent": own.accent, "--goiaba-funda": own.accent}
    if own.boxes is not None:
        rules["background"] = own.boxes
        rules["color"] = best_ink([own.boxes])
        rules["padding"] = "calc(14 * var(--px, 1px)) calc(24 * var(--px, 1px))"
    return _rule(name, (added_item(at),), rules)


def _card(name: str, element: str, own: PartColors) -> str:
    """An item of the picture template."""
    css = _rule(name, (element,), neon_names(_whole(own)))
    boxes = [f"{element}{each}" for each in BOXES]
    if own.boxes is not None:
        css += _rule(name, boxes, {"background": f"{own.boxes} !important"})
    if own.accent is not None:
        filled = {
            "background": f"{own.accent} !important",
            "color": f"{best_ink([own.accent])} !important",
        }
        icon = {"color": f"{own.accent} !important"}
        edge = {"border-color": f"{faded(own.accent, _EDGE)} !important"}
        css += _rule(name, boxes, edge)
        css += _rule(name, [f"{element} {each}" for each in ICONS], icon)
        css += _rule(name, [f"{element} {each}" for each in ON_ACCENT], filled)
    return css


def _paper(name: str, at: int, own: PartColors) -> str:
    """A point of the paper template: its label, or the box to tick."""
    label, box = paper_item(at)
    edge = {} if own.accent is None else {"stroke": own.accent}
    return _rule(name, (label,), paper_names(Colors(boxes=own.boxes))) + _rule(
        name, (box,), edge
    )


def item_colors(name: str, parts: Mapping[str, PartColors], *, on_paper: bool) -> str:
    """The rules for the items of slide ``name`` that have colours of their own."""
    css = ""
    for part, own in parts.items():
        item = item_of(part)
        if item is None:
            continue
        if item[0] == ADDED_KEY:
            css += _added(name, item[1], own)
        elif on_paper:
            css += _paper(name, item[1], own)
        else:
            css += _card(name, picture_part(part)[0], own)
    return css


__all__ = ["item_colors"]
