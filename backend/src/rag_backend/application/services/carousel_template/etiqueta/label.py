"""The paper label: a double rule, a printed field name and a handwritten text."""

from __future__ import annotations

import html
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    HAND_FACE,
    Box,
    fit_line,
    fit_lines,
    text_width,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN

_INNER = 44
_INNER_SHARE = 0.12
_INNER_LEAST = 36
_BASELINE = 0.8
_LIFT = 14
_HAND_ROOM = 0.5
_TWO_LINES = 0.27
_STRUCK_SHARE = 0.46
_GAP = 24
_SAYS_TO = frozenset({"para", "pra", "pro", "to", "for"})


@dataclass(frozen=True)
class LabelBox:
    """Where a label sits and how far it is turned."""

    x: float
    y: float
    w: float
    h: float
    r: float = 0


@dataclass(frozen=True)
class LabelText:
    """What a label says: its field name, the lines, and a crossed-out old text."""

    lines: tuple[str, ...] = ()
    field: str = ""
    struck: str = ""


def hand_text(text: str, box: LabelBox, *, anchor: str = "middle") -> str:
    """Handwriting that fits ``box``, sitting on its bottom edge."""
    if not text:
        return ""
    size = fit_line(text, Box(box.w, box.h))
    x = box.x + box.w / 2 if anchor == "middle" else box.x
    return (
        f'<text class="hand" data-fit="{box.w:.0f}" '
        f'x="{x:.1f}" y="{box.y + box.h:.1f}" '
        f'font-size="{size:.1f}" text-anchor="{anchor}">{html.escape(text)}</text>'
    )


def struck_text(text: str, box: LabelBox) -> str:
    """Handwriting crossed out twice by hand."""
    if not text:
        return ""
    size = fit_line(text, Box(box.w, box.h))
    middle = box.y + box.h - size * 0.27
    left = box.x - 12
    right = box.x + text_width(text, HAND_FACE, size) + 12
    third = (right - left) / 3
    first = f"M{left:.0f} {middle:.0f}c{third:.0f} -22 {2 * third:.0f} 14"
    second = f"M{left + 8:.0f} {middle + 16:.0f}c{third:.0f} 6 {2 * third:.0f} -24"
    return (
        hand_text(text, box, anchor="start")
        + f'<path class="strike" d="{first} {3 * third:.0f} -14'
        f'{second} {3 * third - 12:.0f} -10"/>'
    )


def _inner(box: LabelBox) -> float:
    """The space beside the writing: less on a small label, always inside its border."""
    return min(_INNER, max(_INNER_LEAST, box.w * _INNER_SHARE))


def _two_lines(lines: tuple[str, ...], box: LabelBox) -> str:
    """Two lines of one size, from the left, as a note written in a hurry."""
    width = box.w - 2 * _INNER - 48
    size = fit_lines(lines, Box(width, box.h * _TWO_LINES))
    left, first = box.x + _INNER + 14, box.y + box.h * 0.5
    return "".join(
        hand_text(
            text,
            LabelBox(left, first + index * size * 1.18 - size, width, size),
            anchor="start",
        )
        for index, text in enumerate(lines)
    )


def _one_line(text: LabelText, box: LabelBox) -> str:
    line = box.y + box.h * _BASELINE - _LIFT
    inner = _inner(box)
    left, width = box.x + inner, box.w - 2 * inner
    name = text.lines[0] if text.lines else ""
    if not text.struck:
        room = box.h * _HAND_ROOM
        return hand_text(name, LabelBox(left, line - room, width, room))
    old_width = width * _STRUCK_SHARE
    old_room, new_room = box.h * 0.34, box.h * 0.62
    return struck_text(
        text.struck, LabelBox(left, line - 36 - old_room, old_width, old_room)
    ) + hand_text(
        name,
        LabelBox(
            left + old_width + _GAP,
            line - new_room,
            width - old_width - _GAP,
            new_room,
        ),
    )


def _rect(css: str, box: LabelBox, inset: tuple[int, int]) -> str:
    """A rectangle ``inset`` = (margin, corner radius) inside the label."""
    margin, radius = inset
    return (
        f'<rect class="{css}" x="{box.x + margin}" y="{box.y + margin}" '
        f'width="{box.w - 2 * margin}" height="{box.h - 2 * margin}" rx="{radius}"/>'
    )


def paper_label(text: LabelText, box: LabelBox) -> str:
    """Cut paper with its rules, field name and handwriting."""
    inner = _inner(box)
    left, right = box.x + inner, box.x + box.w - inner
    if len(text.lines) > 1:
        writing = _two_lines(text.lines, box)
    else:
        base = box.y + box.h * _BASELINE
        writing = f'<path class="line" d="M{left} {base:.0f}H{right}"/>'
        writing += _one_line(text, box)
    field = html.escape(text.field)
    printed = (
        f'<text class="field" x="{left}" y="{box.y + 60}">{field}</text>'
        if field
        else ""
    )
    center = f"{box.x + box.w / 2} {box.y + box.h / 2}"
    return (
        f'<g class="label" transform="rotate({box.r} {center})">'
        f'<g filter="url(#cut)">{_rect("paper", box, (0, 10))}</g>'
        f"{_rect('rule', box, (16, 4))}{_rect('rule thin', box, (26, 2))}"
        f"{printed}{writing}</g>"
    )


def send_field(lines: tuple[str, ...], language: str, *, repeats: bool) -> str:
    """The word printed over who to send a carousel to; nothing over no name.

    A text that starts with that word itself has it only once, unless it ``repeats``.
    """
    first = lines[0].casefold().split(maxsplit=1)[:1] if lines else []
    if not first or (first[0] in _SAYS_TO and not repeats):
        return ""
    return "to" if language == LANGUAGE_EN else "para"


__all__ = [
    "LabelBox",
    "LabelText",
    "hand_text",
    "paper_label",
    "send_field",
    "struck_text",
]
