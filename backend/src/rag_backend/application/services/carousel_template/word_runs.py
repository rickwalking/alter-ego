"""The style of a text and of some of its words, as CSS and as marks around them.

Words are found in the text a reader sees. Emphasis inside them stays: the marks close
before each sign of emphasis and open again after it, so the page's elements nest.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import groupby

from rag_backend.domain.models.slide_look import TextStyle, WordStyle
from rag_backend.domain.slide_fonts import FAMILIES

_BOLD, _PLAIN = 800, 400
_SIGN = re.compile(r"\*\*|</?strong>|`", re.IGNORECASE)


@dataclass(frozen=True)
class WordMarks:
    """What goes around styled words; ``style`` names a rule in one character."""

    start: str
    end: str
    style: Callable[[str], str]
    weighed: bool = True


def _slant(style: TextStyle | WordStyle) -> str:
    if style.italic is None:
        return ""
    return "font-style:italic" if style.italic else "font-style:normal"


def _joined(*rules: str) -> str:
    return ";".join(rule for rule in rules if rule)


def _family(style: TextStyle) -> str:
    """The family; a weight or slant it does not have is not imitated."""
    if style.family is None:
        return ""
    return f"font-family:'{style.family}',sans-serif;font-synthesis:none"


def _weight(style: TextStyle) -> int | None:
    """The weight asked for, or the nearest one the family has."""
    if style.weight is None or style.family is None:
        return style.weight
    family = FAMILIES[style.family]
    return max(family.lightest, min(family.heaviest, style.weight))


def text_css(style: TextStyle | None, *, weighed: bool) -> str:
    """The rules of one whole text; without ``weighed`` its weight stays."""
    if style is None:
        return ""
    weight = _weight(style)
    return _joined(
        _family(style),
        f"font-weight:{weight}" if weight and weighed else "",
        _slant(style),
        f"color:{style.color}" if style.color else "",
        f"text-align:{style.align}" if style.align else "",
    )


def _word_css(style: WordStyle, *, weighed: bool) -> str:
    weight = _BOLD if style.bold else _PLAIN
    return _joined(
        f"font-weight:{weight}" if style.bold is not None and weighed else "",
        _slant(style),
        f"color:{style.color}" if style.color else "",
    )


def _shown(text: str) -> list[int]:
    """Where each character a reader sees is in ``text``."""
    signs = {at for found in _SIGN.finditer(text) for at in range(*found.span())}
    return [at for at in range(len(text)) if at not in signs]


def _place(shown: str, style: WordStyle) -> range | None:
    """Where the words are in what a reader sees; None when they are gone."""
    start = -1
    for _ in range(style.nth):
        start = shown.find(style.words, start + 1)
        if start < 0:
            return None
    return range(start, start + len(style.words))


def mark_words(text: str, styles: Sequence[WordStyle], marks: WordMarks) -> str:
    """``text`` with marks around its styled words; a later style wins."""
    places = _shown(text)
    shown = "".join(text[at] for at in places)
    rules = [""] * len(text)
    for style in styles:
        found = _place(shown, style)
        for at in found or ():
            rules[places[at]] = _word_css(style, weighed=marks.weighed)
    if not any(rules):
        return text
    runs = []
    for rule, group in groupby(enumerate(text), key=lambda each: rules[each[0]]):
        run = "".join(character for _, character in group)
        if rule:
            run = f"{marks.start}{marks.style(rule)}{run}{marks.end}"
        runs.append(run)
    return "".join(runs)


__all__ = ["WordMarks", "mark_words", "text_css"]
