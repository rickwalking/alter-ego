"""Draw the parts of a slide where a person moved them, over any template.

The rules travel in a stylesheet of their own. Without it the slide is as the template
made it, which is how the checks of a template look at it: a part a person moved is
judged by where it lies, not by where the template wants it.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from rag_backend.domain.models.slide_look import (
    LOOK_KEY,
    Move,
    SlideLook,
    look_of,
)
from rag_backend.domain.slide_additions import ADDED_KEY, added_texts

MOVES_ATTRIBUTE = "data-moves"
LABEL_PART, DRAWING_PART = "label", "drawing"
ADDED_EDGE = 90
"""Where an added text starts, from the left and the top, before it is moved."""

_STATS = "stats"
_ITEM = re.compile(r"^(\w+)\[(\d+)\]$")
_CARDS = ":is(.feature-item, .summary-item, .pov-check-item)"
_NUMBERS = ".stat-card"
_LINES_BEFORE_BOXES = 2
"""The sheet of a checklist and its rules are drawn before the boxes to tick."""


def part_of(path: str) -> str:
    """The part a text moves with: its item, or itself."""
    return path.partition(".")[0]


def drawn_look(slide: Mapping[str, object]) -> SlideLook | None:
    """The look of a slide, with a place for every text a person added to it.

    An added text has no place of the template's own, so it counts as moved even where
    it lies at the start.
    """
    raw = slide.get(LOOK_KEY)
    look = raw if isinstance(raw, SlideLook) else look_of(raw)
    added = {
        f"{ADDED_KEY}[{at}]": Move() for at, _ in added_texts(slide.get(ADDED_KEY))
    }
    if not added:
        return look
    look = look or SlideLook()
    return look.model_copy(update={"moves": added | look.moves})


def moved_mark(part: str) -> str:
    """The sign, among the rules of a text, that its part was moved."""
    return f"--moved:'{part}'"


def moved_style(rules: str) -> str:
    """The stylesheet with ``rules``; nothing for a page where nothing was moved."""
    return f"<style {MOVES_ATTRIBUTE}>\n{rules}</style>" if rules else ""


def colored_style(rules: str) -> str:
    """The stylesheet of the items with colours of their own.

    A template's checks look at a slide without it too: a colour a person chose for an
    item is judged by whether the text on it can be read.
    """
    return f'<style {MOVES_ATTRIBUTE}="colors">\n{rules}</style>' if rules else ""


def _text(part: str) -> str:
    return f'slide-text[style*="{moved_mark(part)}"]'


def _rule(name: str, targets: Sequence[str], body: str) -> str:
    return f"{', '.join(f'{name} {each}' for each in targets)} {{ {body} }}\n"


def picture_part(part: str) -> tuple[str, str]:
    """The element of a part, and the ones around it that would cut it off."""
    item = _ITEM.match(part)
    if part == LABEL_PART:
        return ".look-label", ":has(.look-label)"
    if item is None:
        return f":has(> {_text(part)})", f":has(> * {_text(part)})"
    drawn = _NUMBERS if item[1] == _STATS else _CARDS
    element = f"{drawn}:nth-child({int(item[2]) + 1})"
    return element, f":has({element})"


def _added_place(name: str, at: int, move: Move) -> str:
    """The rule that shows an added text of slide ``name`` where it was put.

    It gets a place and no shift, so its lines end at the edge of the slide.
    """
    left, top = ADDED_EDGE + move.x, ADDED_EDGE + move.y
    return (
        f"{name} {added_item(at)} {{ display: flex; "
        f"left: calc({left} * var(--px, 1px)); top: calc({top} * var(--px, 1px)); }}\n"
    )


def _parted(name: str, moves: Mapping[str, Move]) -> tuple[str, dict[str, Move]]:
    """The rules of the added texts, and the moves of the template's own parts."""
    css, own = "", {}
    for part, move in moves.items():
        item = _ITEM.match(part)
        if item is not None and item[1] == ADDED_KEY:
            css += _added_place(name, int(item[2]), move)
        else:
            own[part] = move
    return css, own


def picture_moves(name: str, moves: Mapping[str, Move]) -> str:
    """The rules for slide ``name`` of the picture template."""
    css, own = _parted(name, moves)
    for part, move in own.items():
        element, around = picture_part(part)
        place = f"calc({move.x} * var(--px)) calc({move.y} * var(--px))"
        css += _rule(name, (element,), f"translate: {place} !important;")
        css += _rule(name, (around,), "overflow: visible !important;")
    return css


def paper_item(at: int) -> tuple[str, str]:
    """The label and the box to tick of a point of the paper template."""
    return (
        f".art > .label:nth-child({at + 1})",
        f".art .box:nth-of-type({at + 1 + _LINES_BEFORE_BOXES})",
    )


def added_item(at: int) -> str:
    """The element of an added text."""
    return f'.added-item[data-added="{at}"]'


def item_of(part: str) -> tuple[str, int] | None:
    """The list and the place of a part that is an item; None for any other."""
    item = _ITEM.match(part)
    return (item[1], int(item[2])) if item else None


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
    label, box = paper_item(int(item[2]))
    across = place.replace(" ", ", ")
    return [
        ((f".points > li:nth-child({at})",), f"transform: translate({across});"),
        ((label, box), shift),
    ]


def paper_moves(name: str, moves: Mapping[str, Move]) -> str:
    """The rules for slide ``name`` of the paper template."""
    css, own = _parted(name, moves)
    return css + "".join(
        _rule(name, targets, body)
        for part, move in own.items()
        for targets, body in _paper_part(part, f"{move.x}px {move.y}px")
    )


__all__ = [
    "ADDED_EDGE",
    "DRAWING_PART",
    "LABEL_PART",
    "MOVES_ATTRIBUTE",
    "added_item",
    "colored_style",
    "drawn_look",
    "item_of",
    "moved_mark",
    "moved_style",
    "paper_item",
    "paper_moves",
    "part_of",
    "picture_moves",
    "picture_part",
]
