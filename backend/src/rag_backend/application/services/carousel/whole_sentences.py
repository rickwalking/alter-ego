"""The whole sentences of a text that fit its room. Pure.

Nothing here ends a text inside a sentence: a text of which no sentence fits has none to
give, and the caller decides what that means for the slide.
"""

from __future__ import annotations

import re

from rag_backend.application.services.carousel.copy_hygiene_text import (
    ELLIPSIS_MARKS,
    plain_text,
)

_CLOSERS = r"[\"'\u201d\u2019\u00bb)*]*(?:</strong>)?"
_OPENERS = r"(?:\*\*|<strong>|[\"'\u201c\u2018\u00ab(])*"
_END = re.compile(rf"(?P<word>\S*?)(?P<mark>[.!?]+){_CLOSERS}(?=\s|$)")
_NEXT = re.compile(rf"\s+{_OPENERS}[A-ZÀ-ÖØ-Þ0-9]")
_BOLD, _STRONG, _STRONG_END = "**", "<strong>", "</strong>"
_LEADING = "(\"'\u201c\u2018*"
_ABBREVIATIONS = frozenset({
    "approx",
    "aprox",
    "art",
    "arts",
    "av",
    "cf",
    "dr",
    "dra",
    "e.g",
    "ex",
    "fig",
    "i.e",
    "inc",
    "mr",
    "mrs",
    "ms",
    "no",
    "nº",
    "nos",
    "obs",
    "p",
    "p.ex",
    "pág",
    "prof",
    "sr",
    "sra",
    "vs",
})
_ALSO_WORDS = frozenset({"no", "nos", "ex", "ms", "art"})
"""Abbreviations that are words too: they end a sentence unless a number follows."""


def _goes_on(word: str, rest: str) -> bool:
    """Whether the point after ``word`` belongs to an abbreviation."""
    known = word.lstrip(_LEADING).casefold()
    if known not in _ABBREVIATIONS:
        return False
    return known not in _ALSO_WORDS or rest.lstrip()[:1].isdigit()


def _ends(text: str) -> list[int]:
    """Where each sentence of ``text`` ends; words after the last one have no end."""
    found = []
    for match in _END.finditer(text):
        rest = text[match.end() :]
        last = not rest.strip()
        if match["mark"].endswith("..") or not (last or _NEXT.match(rest)):
            continue
        if match["mark"] == "." and not last and _goes_on(match["word"], rest):
            continue
        found.append(match.end())
    return found


def _closed(text: str) -> str:
    """``text`` with the bold closed that went on into the next sentence."""
    if text.count(_BOLD) % 2:
        text += _BOLD
    return text + _STRONG_END * (text.count(_STRONG) - text.count(_STRONG_END))


def whole_sentences_within(text: str, max_characters: int) -> str:
    """The first sentences of ``text`` that fit, each with its end; "" when none does."""
    text = text.strip()
    if len(text) <= max_characters:
        return text
    kept = (_closed(text[:end]) for end in reversed(_ends(text)))
    return next((each for each in kept if len(each) <= max_characters), "")


def stops_halfway(text: str) -> bool:
    """Whether ``text`` ends with an ellipsis or a mark that announces more."""
    plain = plain_text(text)
    return plain.endswith((*ELLIPSIS_MARKS, ",", ":", ";", "-"))


__all__ = ["stops_halfway", "whole_sentences_within"]
