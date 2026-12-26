"""Mark a slide's texts through a renderer, to resize them or edit them in place.

Every template draws a text through the same few helpers and none of them knows which
field it draws. The text is therefore wrapped in private characters before the drawing,
carrying its path and its size step, and the characters become one element after it.
Without a resized or editable text no slide is marked and the page is unchanged.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import cast

from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.domain.constants.carousel import SLIDE_TYPE_CLOSING
from rag_backend.domain.text_sizes import (
    MAX_SIZE_STEP,
    MIN_SIZE_STEP,
    TEXT_SIZES_KEY,
    size_factor,
)

EDIT_ATTRIBUTE = "data-edit"
TEXT_ELEMENT = "slide-text"
"""An element no template styles: its rules for ``span`` must not reach a text."""

_OPEN, _CLOSE = "\ue000", "\ue001"
_FIRST_PATH, _FIRST_STEP = 0xE100, 0xE200
_MAX_PATHS = _FIRST_STEP - _FIRST_PATH
_START = re.compile(rf"{_OPEN}([\ue100-\ue1ff])([\ue200-\ue2ff])")
_MARKED = re.compile(rf"{_START.pattern}(.*?){_CLOSE}", re.DOTALL)
_OWN = re.compile(r"[\ue000-\ue2ff]")
_PLAIN_FIELDS = ("heading", "body", "tldr_strip")
_ITEM_FIELDS = ("features", "summary_points", "stats")
_FEATURES, _ACTIONS = "features", "actions"


@dataclass(frozen=True)
class MarkedDeck:
    """The slides to draw and what each mark in them stands for."""

    slides: list[SlideDict]
    paths: tuple[str, ...] = ()


@dataclass(frozen=True)
class MarkUse:
    """What the marks become: editable elements, scaled elements, or both."""

    editing: bool = False
    scaling: bool = True


def has_marks(slides: Sequence[SlideDict]) -> bool:
    """Whether any slide has a text to mark."""
    return any(slide.get(TEXT_SIZES_KEY) for slide in slides)


class _Marker:
    """Wraps texts, remembering which path each mark stands for."""

    def __init__(self) -> None:
        self.paths: list[str] = []

    def mark(self, text: object, path: str, steps: Mapping[str, int]) -> object:
        """``text`` between marks, or as it is when it is empty or not asked for."""
        if path not in steps or not isinstance(text, str):
            return text
        words = _OWN.sub("", text).strip()
        if not words:
            return text
        if path not in self.paths:
            if len(self.paths) == _MAX_PATHS:
                return text
            self.paths.append(path)
        number = chr(_FIRST_PATH + self.paths.index(path))
        step = chr(_FIRST_STEP + steps[path] - MIN_SIZE_STEP)
        return f"{_OPEN}{number}{step}{words}{_CLOSE}"

    def slide(self, slide: SlideDict) -> SlideDict:
        """``slide`` with its texts marked; the given one is left alone."""
        steps = slide.get(TEXT_SIZES_KEY)
        if not steps:
            return slide
        marked: dict[str, object] = dict(slide)
        for field in _PLAIN_FIELDS:
            if field in marked:
                marked[field] = self.mark(marked[field], field, steps)
        for field in _ITEM_FIELDS:
            items = marked.get(field)
            if isinstance(items, list):
                closing = slide["type"] == SLIDE_TYPE_CLOSING and field == _FEATURES
                name = _ACTIONS if closing else field
                marked[field] = [
                    {
                        key: self.mark(value, f"{name}[{index}].{key}", steps)
                        for key, value in item.items()
                    }
                    for index, item in enumerate(items)
                ]
        return cast(SlideDict, marked)


def mark_deck(slides: Sequence[SlideDict]) -> MarkedDeck:
    """The slides with every text their ``text_sizes`` names between marks."""
    marker = _Marker()
    return MarkedDeck(
        [marker.slide(slide) for slide in slides],
        tuple(marker.paths),
    )


def without_marks(text: str) -> str:
    """``text`` as a reader sees it, for measuring and for attributes."""
    return _OWN.sub("", text) if _OPEN in text else text


def mark_factor(text: str) -> float:
    """How many times its own size a marked text is; 1 for any other."""
    match = _START.search(text)
    if match is None:
        return 1.0
    step = ord(match.group(2)) - _FIRST_STEP + MIN_SIZE_STEP
    return size_factor(max(MIN_SIZE_STEP, min(MAX_SIZE_STEP, step)))


def resolve_marks(page: str, paths: Sequence[str], use: MarkUse) -> str:
    """``page`` with each mark turned into the element ``use`` asks for."""

    def element(match: re.Match[str]) -> str:
        path = paths[ord(match.group(1)) - _FIRST_PATH]
        factor = mark_factor(match.group(0)) if use.scaling else 1.0
        attributes = ""
        if use.editing:
            attributes += f' {EDIT_ATTRIBUTE}="{html.escape(path, quote=True)}"'
        if factor != 1:
            attributes += f' style="display:block;font-size:{factor:.3f}em"'
        words = match.group(3)
        if not attributes:
            return words
        return f"<{TEXT_ELEMENT}{attributes}>{words}</{TEXT_ELEMENT}>"

    return _OWN.sub("", _MARKED.sub(element, page))


def draw_marked(
    slides: list[SlideDict], draw: Callable[[list[SlideDict]], str], use: MarkUse
) -> str:
    """The page ``draw`` makes, with the text sizes a person set.

    A deck nobody resized or edits is drawn exactly as ``draw`` returns it.
    """
    if not has_marks(slides):
        return draw(slides)
    marked = mark_deck(slides)
    return resolve_marks(draw(marked.slides), marked.paths, use)


__all__ = [
    "EDIT_ATTRIBUTE",
    "TEXT_ELEMENT",
    "MarkUse",
    "MarkedDeck",
    "draw_marked",
    "has_marks",
    "mark_deck",
    "mark_factor",
    "resolve_marks",
    "without_marks",
]
