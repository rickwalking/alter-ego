"""Mark a slide's texts through a renderer, to style them or edit them in place.

Every template draws a text through the same few helpers and none of them knows which
field it draws. The text is therefore wrapped in private characters before the drawing,
carrying its path, its size step and its style, and the characters become one element
after it. Words with a style of their own get marks inside those. Without a styled or
editable text no slide is marked and the page is unchanged.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import cast

from rag_backend.application.services.carousel.types import SlideDict
from rag_backend.application.services.carousel_template.moved_parts import (
    drawn_look,
    moved_mark,
    part_of,
)
from rag_backend.application.services.carousel_template.word_runs import (
    WordMarks,
    mark_words,
    text_css,
)
from rag_backend.domain.citations import SOURCE_LINE_KEY
from rag_backend.domain.closing_line import CLOSING_LINE_KEY
from rag_backend.domain.constants import LANGUAGE_PT
from rag_backend.domain.constants.carousel import SLIDE_TYPE_CLOSING
from rag_backend.domain.models.slide_look import (
    Move,
    SlideLook,
    TextStyle,
    WordStyle,
)
from rag_backend.domain.slide_additions import ADDED_KEY
from rag_backend.domain.slide_fonts import (
    FAMILIES,
    FAMILY_NAMES,
    FamilyName,
    font_address,
)
from rag_backend.domain.text_sizes import (
    MAX_SIZE_STEP,
    MIN_SIZE_STEP,
    TEXT_SIZES_KEY,
    size_factor,
)

EDIT_ATTRIBUTE = "data-edit"
TEXT_ELEMENT = "slide-text"
SIZED_ATTRIBUTE = "data-sized"
"""An element no template styles: its rules for ``span`` must not reach a text."""

WORD_ELEMENT = "slide-word"
ALIGN_ATTRIBUTE = "data-align"

_OPEN, _CLOSE = "\ue000", "\ue001"
_WORD_OPEN, _WORD_CLOSE = "\ue002", "\ue003"
_FIRST_PATH, _FIRST_STEP, _FIRST_STYLE = 0xE100, 0xE200, 0xE300
_FIRST_FAMILY = 0xE400
"""No family of its own; the ones after it are in the order of their list."""

_MAX_STYLES = 0x100
_MAX_PATHS = _FIRST_STEP - _FIRST_PATH
_START = re.compile(
    rf"{_OPEN}([\ue100-\ue1ff])([\ue200-\ue2ff])([\ue300-\ue3ff])([\ue400-\ue4ff])"
)
_MARKED = re.compile(rf"{_START.pattern}(.*?){_CLOSE}", re.DOTALL)
_WORD = re.compile(rf"{_WORD_OPEN}([\ue300-\ue3ff])(.*?){_WORD_CLOSE}", re.DOTALL)
_OWN = re.compile(r"[\ue000-\ue4ff]")
_HEAD_END = "</head>"
_ALIGNED = re.compile(r"text-align:(\w+)")
_PLAIN_FIELDS = ("heading", "body", "tldr_strip", CLOSING_LINE_KEY, SOURCE_LINE_KEY)
_ITEM_FIELDS = ("features", "summary_points", "stats", ADDED_KEY)
_FEATURES, _ACTIONS = "features", "actions"
_ITEM_TEXTS = ("title", "body", "label", "value", "detail")


@dataclass(frozen=True)
class MarkedDeck:
    """The slides to draw and what each mark in them stands for."""

    slides: list[SlideDict]
    paths: tuple[str, ...] = ()
    styles: tuple[str, ...] = ("",)
    families: frozenset[FamilyName] = frozenset()


@dataclass(frozen=True)
class MarkUse:
    """What the marks become: editable elements, scaled elements, or both.

    Without ``scaling`` the template measures its own type. Without ``weighing`` a text
    also keeps the weight it was measured with.
    """

    editing: bool = False
    scaling: bool = True
    weighing: bool = True
    language: str = LANGUAGE_PT


@dataclass(frozen=True)
class _Plan:
    """What a person did to the texts of one slide, by path."""

    steps: Mapping[str, int]
    styles: Mapping[str, TextStyle]
    words: Mapping[str, Sequence[WordStyle]]
    moves: Mapping[str, Move]

    def names(self, path: str) -> bool:
        """Whether the text has to be found again in the page."""
        styled = path in self.steps or path in self.styles or path in self.words
        return styled or part_of(path) in self.moves

    def css(self, path: str, *, weighed: bool) -> str:
        """The rules of the text itself, and the sign that its part was moved."""
        rules = text_css(self.styles.get(path), weighed=weighed)
        moved = moved_mark(part_of(path)) if part_of(path) in self.moves else ""
        return ";".join(each for each in (rules, moved) if each)


def _plan(slide: SlideDict, language: str) -> _Plan | None:
    """The plan of a slide, or None when none of its texts is marked."""
    look = drawn_look(slide) or SlideLook()
    plan = _Plan(
        slide.get(TEXT_SIZES_KEY) or {},
        look.styles_of(language),
        look.words_of(language),
        look.moves,
    )
    marked = plan.steps or plan.styles or plan.words or plan.moves
    return plan if marked else None


def has_marks(slides: Sequence[SlideDict], language: str = LANGUAGE_PT) -> bool:
    """Whether any slide has a text to mark."""
    return any(_plan(slide, language) for slide in slides)


class _Marker:
    """Wraps texts, remembering which path and style each mark stands for."""

    def __init__(self, use: MarkUse) -> None:
        self.use = use
        self.paths: list[str] = []
        self.styles: list[str] = [""]
        self.families: set[FamilyName] = set()

    def _style(self, css: str) -> str:
        """The character of a style; the plain one when there is no room for more."""
        if css not in self.styles and len(self.styles) < _MAX_STYLES:
            self.styles.append(css)
        known = self.styles.index(css) if css in self.styles else 0
        return chr(_FIRST_STYLE + known)

    def _family(self, style: TextStyle | None) -> str:
        """The character of a text's family, which is remembered."""
        if style is None or style.family is None:
            return chr(_FIRST_FAMILY)
        self.families.add(style.family)
        return chr(_FIRST_FAMILY + 1 + FAMILY_NAMES.index(style.family))

    def mark(self, text: object, path: str, plan: _Plan) -> object:
        """``text`` between marks, or as it is when it is empty or not asked for."""
        if not plan.names(path) or not isinstance(text, str):
            return text
        words = _OWN.sub("", text).strip()
        if not words:
            return text
        if path not in self.paths:
            if len(self.paths) == _MAX_PATHS:
                return text
            self.paths.append(path)
        number = chr(_FIRST_PATH + self.paths.index(path))
        step = chr(_FIRST_STEP + plan.steps.get(path, 0) - MIN_SIZE_STEP)
        weighed = self.use.weighing
        style = self._style(plan.css(path, weighed=weighed))
        style += self._family(plan.styles.get(path))
        marks = WordMarks(_WORD_OPEN, _WORD_CLOSE, self._style, weighed)
        words = mark_words(words, plan.words.get(path, ()), marks)
        return f"{_OPEN}{number}{step}{style}{words}{_CLOSE}"

    def slide(self, slide: SlideDict) -> SlideDict:
        """``slide`` with its texts marked; the given one is left alone."""
        plan = _plan(slide, self.use.language)
        if plan is None:
            return slide
        marked: dict[str, object] = dict(slide)
        for field in _PLAIN_FIELDS:
            if field in marked:
                marked[field] = self.mark(marked[field], field, plan)
        for field in _ITEM_FIELDS:
            items = marked.get(field)
            if isinstance(items, list):
                closing = slide["type"] == SLIDE_TYPE_CLOSING and field == _FEATURES
                name = _ACTIONS if closing else field
                marked[field] = [
                    {
                        key: self.mark(value, f"{name}[{index}].{key}", plan)
                        if key in _ITEM_TEXTS
                        else value
                        for key, value in item.items()
                    }
                    for index, item in enumerate(items)
                ]
        return cast(SlideDict, marked)


def mark_deck(slides: Sequence[SlideDict], use: MarkUse | None = None) -> MarkedDeck:
    """The slides with every text a person resized or styled between marks."""
    marker = _Marker(use or MarkUse())
    return MarkedDeck(
        [marker.slide(slide) for slide in slides],
        tuple(marker.paths),
        tuple(marker.styles),
        frozenset(marker.families),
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


def mark_width(text: str) -> float:
    """How much wider than the template's font a marked text runs; 1 for any other."""
    match = _START.search(text)
    chosen = 0 if match is None else ord(match.group(4)) - _FIRST_FAMILY
    return FAMILIES[FAMILY_NAMES[chosen - 1]].width if chosen else 1.0


def _with_words(text: str, styles: Sequence[str]) -> str:
    """``text`` with an element around each styled run of words."""

    def element(match: re.Match[str]) -> str:
        style = styles[ord(match.group(1)) - _FIRST_STYLE]
        return f'<{WORD_ELEMENT} style="{style}">{match.group(2)}</{WORD_ELEMENT}>'

    return _WORD.sub(element, text)


def _text_attributes(factor: float, style: str) -> str:
    """The attributes of a text at ``factor`` times its size, with its own style."""
    if factor == 1 and not style:
        return ""
    aligned = _ALIGNED.search(style)
    side = f' {ALIGN_ATTRIBUTE}="{aligned[1]}"' if aligned else ""
    rules = [
        "display:block" if factor != 1 or aligned else "",
        f"font-size:{factor:.3f}em" if factor != 1 else "",
        style,
    ]
    return f'{side} style="{";".join(rule for rule in rules if rule)}"'


def _addresses(deck: MarkedDeck) -> list[str]:
    """The stylesheets of the chosen families, ready to stand in the page."""
    return [
        html.escape(font_address(name), quote=True) for name in sorted(deck.families)
    ]


def resolve_marks(page: str, deck: MarkedDeck, use: MarkUse) -> str:
    """``page`` with each mark turned into the element ``use`` asks for."""

    def element(match: re.Match[str]) -> str:
        attributes = ""
        if use.editing:
            path = deck.paths[ord(match.group(1)) - _FIRST_PATH]
            attributes += f' {EDIT_ATTRIBUTE}="{html.escape(path, quote=True)}"'
        factor = mark_factor(match.group(0))
        style = deck.styles[ord(match.group(3)) - _FIRST_STYLE]
        attributes += _text_attributes(factor if use.scaling else 1.0, style)
        if factor != 1 and not use.scaling:
            attributes += f" {SIZED_ATTRIBUTE}"
        words = _with_words(match.group(5), deck.styles)
        if not attributes:
            return words
        return f"<{TEXT_ELEMENT}{attributes}>{words}</{TEXT_ELEMENT}>"

    drawn = _OWN.sub("", _MARKED.sub(element, page))
    if not deck.families:
        return drawn
    links = "".join(
        f'<link href="{address}" rel="stylesheet">\n' for address in _addresses(deck)
    )
    return drawn.replace(_HEAD_END, f"{links}{_HEAD_END}", 1)


def draw_marked(
    slides: list[SlideDict], draw: Callable[[list[SlideDict]], str], use: MarkUse
) -> str:
    """The page ``draw`` makes, with the text sizes and styles a person set.

    A deck nobody styled or edits is drawn exactly as ``draw`` returns it.
    """
    if not has_marks(slides, use.language):
        return draw(slides)
    marked = mark_deck(slides, use)
    return resolve_marks(draw(marked.slides), marked, use)


__all__ = [
    "ALIGN_ATTRIBUTE",
    "EDIT_ATTRIBUTE",
    "SIZED_ATTRIBUTE",
    "TEXT_ELEMENT",
    "WORD_ELEMENT",
    "MarkUse",
    "MarkedDeck",
    "draw_marked",
    "has_marks",
    "mark_deck",
    "mark_factor",
    "mark_width",
    "resolve_marks",
    "without_marks",
]
