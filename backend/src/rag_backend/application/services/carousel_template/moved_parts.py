"""Draw the parts of a slide where a person moved them, over any template.

The rules travel in a stylesheet of their own. Without it the slide is as the template
made it, which is how the checks of a template look at it: a part a person moved is
judged by where it lies, not by where the template wants it.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from rag_backend.domain.models.slide_look import Move

MOVES_ATTRIBUTE = "data-moves"
LABEL_PART, DRAWING_PART = "label", "drawing"
_STATS = "stats"
_ITEM = re.compile(r"^(\w+)\[(\d+)\]$")
_CARDS = ":is(.feature-item, .summary-item, .pov-check-item)"
_NUMBERS = ".stat-card"
_LINES_BEFORE_BOXES = 2
"""The sheet of a checklist and its rules are drawn before the boxes to tick."""


def part_of(path: str) -> str:
    """The part a text moves with: its item, or itself."""
    return path.partition(".")[0]


def moved_mark(part: str) -> str:
    """The sign, among the rules of a text, that its part was moved."""
    return f"--moved:'{part}'"


def moved_style(rules: str) -> str:
    """The stylesheet with ``rules``; nothing for a page where nothing was moved."""
    return f"<style {MOVES_ATTRIBUTE}>\n{rules}</style>" if rules else ""


def _text(part: str) -> str:
    return f'slide-text[style*="{moved_mark(part)}"]'


def _rule(name: str, targets: Sequence[str], body: str) -> str:
    return f"{', '.join(f'{name} {each}' for each in targets)} {{ {body} }}\n"


def _picture_part(part: str) -> tuple[str, str]:
    """The element of a part, and the ones around it that would cut it off."""
    item = _ITEM.match(part)
    if part == LABEL_PART:
        return ".look-label", ":has(.look-label)"
    if item is None:
        return f":has(> {_text(part)})", f":has(> * {_text(part)})"
    drawn = _NUMBERS if item[1] == _STATS else _CARDS
    element = f"{drawn}:nth-child({int(item[2]) + 1})"
    return element, f":has({element})"


def picture_moves(name: str, moves: Mapping[str, Move]) -> str:
    """The rules for slide ``name`` of the picture template."""
    css = ""
    for part, move in moves.items():
        element, around = _picture_part(part)
        place = f"calc({move.x} * var(--px)) calc({move.y} * var(--px))"
        css += _rule(name, (element,), f"translate: {place} !important;")
        css += _rule(name, (around,), "overflow: visible !important;")
    return css


def _paper_part(part: str, place: str) -> list[tuple[tuple[str, ...], str]]:
    """The elements of a part and how each moves.

    A point has its place and its turn already, so it is moved inside them; its label
    or box is drawn apart and goes along.
    """
    item = _ITEM.match(part)
    shift = f"translate: {place};"
    if part == DRAWING_PART:
        return [(("[data-art]",), shift)]
    if item is None:
        return [((f".copy > :has(> {_text(part)})",), shift)]
    at = int(item[2]) + 1
    label = f".art > .label:nth-child({at})"
    box = f".art .box:nth-of-type({at + _LINES_BEFORE_BOXES})"
    across = place.replace(" ", ", ")
    return [
        ((f".points > li:nth-child({at})",), f"transform: translate({across});"),
        ((label, box), shift),
    ]


def paper_moves(name: str, moves: Mapping[str, Move]) -> str:
    """The rules for slide ``name`` of the paper template."""
    return "".join(
        _rule(name, targets, body)
        for part, move in moves.items()
        for targets, body in _paper_part(part, f"{move.x}px {move.y}px")
    )


__all__ = [
    "DRAWING_PART",
    "LABEL_PART",
    "MOVES_ATTRIBUTE",
    "moved_mark",
    "moved_style",
    "paper_moves",
    "part_of",
    "picture_moves",
]
