"""Keep the "Fonte: ..." lines of a text true. Pure.

A model that is asked for a source it was not given writes "Fonte: conteúdo fornecido"
and today's date. Each such line is read again from what is known:

- a source that is known is written with its publisher, date and address;
- a name the sources themselves mention stays, and so does a date they mention;
- everything else goes, and the line with it when nothing is left.

A text may be JSON, so quotes, braces and backslashes end a line and are never touched.
Running it twice changes nothing.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.source_reference import (
    GENERIC_SOURCE_WORDS,
    MONTHS_EN,
    SOURCE_WORDS,
)
from rag_backend.domain.source_reference import SourceReference
from rag_backend.domain.unknown_facts import without_unknown_facts

_LINE = re.compile(
    r"(?P<before>^|[\n\r]|\\n|\"|(?<=[.!?…])[ \t]+|[ \t]*[(\[]|(?<=>))"
    r"(?P<mark>[ \t]*(?:[-\u2013\u2014•][ \t]+)?(?:\*\*|<strong>)?)"
    r"(?P<word>Fontes?|Sources?|(?<=[(\[])(?:fontes?|sources?))"
    r"[ \t]*(?:\*\*|</strong>)?[ \t]*:"
    r"[ \t]*(?:\*\*|</strong>)?[ \t]*"
    r"(?P<rest>(?:\\u[0-9a-f]{4}|[^\n\r\"{}\\<>()\[\]])*)(?P<after>[)\]]?)"
)
_SENTENCE_END = re.compile(r"(?<=[^\W\d_]{4}|\d{4})[.!?][ \t]+(?=[A-ZÀ-Ý])")
_SPLIT = re.compile(r"\s*[,;•|]\s*|\s+[-\u2013\u2014]\s+|\s+(?:e|and|em|in)\s+")
_ESCAPED = re.compile(r"\\u(00[a-f][0-9a-f]|20[0-9a-f]{2})")
_WORD = re.compile(r"[^\W\d_]+")
_OPENING = "(["
_END = ".!?"
_OWN_TEXT = re.compile(
    r"(?P<lead>^|[.!?…][ \t]+|[\n\r\"]|)(?P<comma>,?[ \t]*)"
    r"\b(?:segundo|conforme|de acordo com|according to|per|based on|com base n?[oa]?)"
    r"[ \t]+(?:(?:o|a|the|your)[ \t]+)?"
    r"(?:(?:conteúdo|texto|material|briefing)[ \t]+(?:fornecido|enviado|recebido)"
    r"|(?:provided|supplied|given)[ \t]+(?:content|text|material|brief))"
    r"(?:[ \t]*,?[ \t]*\(?(?:sem data|undated|no date)\)?)?"
    r"(?P<tail>[ \t]*,[ \t]*|[ \t]*)(?P<next>.?)",
    re.IGNORECASE,
)


def _letter(escaped: re.Match[str]) -> str:
    """The letter a JSON escape such as ``\\u00fa`` stands for."""
    return chr(int(escaped[1], 16))


def _mentions(text: str, name: str) -> bool:
    pattern = rf"(?<!\w){re.escape(name.casefold())}(?!\w)"
    return re.search(pattern, text.casefold()) is not None


def _names(text: str, reference: SourceReference) -> bool:
    """Whether ``text`` names the page; "The Verge" names ``theverge.com`` too."""
    return any(
        _mentions(text, name) or _mentions(text.replace(" ", ""), name)
        for name in reference.names()
    )


def _is_date(segment: str) -> bool:
    """A segment of figures and month names only."""
    months = {month.casefold() for month in MONTHS_EN}
    words = [word.casefold() for word in _WORD.findall(segment)]
    return any(char.isdigit() for char in segment) and set(words) <= months | {"de"}


def _is_generic(segment: str) -> bool:
    words = _WORD.findall(segment.casefold())
    return all(word in GENERIC_SOURCE_WORDS for word in words)


def _agreed(values: Sequence[str]) -> str:
    """The value all of them have, else none."""
    return values[0] if len(set(values)) == 1 else ""


def _site_publisher(pages: Sequence[SourceReference]) -> str:
    """The one publisher a site's pages state; a page may leave it out."""
    return _agreed([each.publisher for each in pages if each.publisher])


def _one_per_site(found: Sequence[SourceReference]) -> list[SourceReference]:
    """Pages of one site the text did not tell apart, with the facts they share."""
    sites: dict[str, list[SourceReference]] = {}
    for each in found:
        sites.setdefault(each.site, []).append(each)
    return [
        SourceReference(
            address=_agreed([each.address for each in pages]) or f"https://{site}",
            publisher=_site_publisher(pages),
            author=_agreed([each.author for each in pages]),
            published=_agreed([each.published for each in pages]),
        )
        for site, pages in sites.items()
    ]


@dataclass(frozen=True, kw_only=True)
class SourceBook:
    """The pages of a carousel, and everything its writer was given to read."""

    references: tuple[SourceReference, ...] = ()
    given: str = ""

    def _named_in(self, rest: str) -> list[SourceReference]:
        """The pages ``rest`` names, by the most telling name it uses."""
        by_title = [
            each
            for each in self.references
            if any(name and _mentions(rest, name) for name in (each.title, each.author))
        ]
        if by_title:
            return by_title
        segments = _SPLIT.split(rest)
        return [
            each
            for each in self.references
            if any(_names(segment, each) for segment in segments)
        ]

    def _said_by_sources(self, rest: str) -> str:
        """The names and dates of ``rest`` that the given texts have too."""
        kept: list[str] = []
        for segment in (part.strip(" .*") for part in _SPLIT.split(rest)):
            if not segment or not _mentions(self.given, segment):
                continue
            if _is_date(segment):
                kept.extend([segment] if kept else [])
            elif not _is_generic(segment):
                kept.append(segment)
        return ", ".join(kept)

    def _facts(self, rest: str, locale: str, *, full: bool) -> tuple[str, int]:
        """What to write after "Fonte:", and how many sources it names."""
        found = _one_per_site(self._named_in(rest))
        if found:
            return "; ".join(e.line(locale, full=full) for e in found), len(found)
        return self._said_by_sources(rest), 1

    def settle(self, text: str, *, full: bool = False) -> str:
        """``text`` with true source lines; ``full`` writes whole addresses."""

        def rewrite(match: re.Match[str]) -> str:
            return self._rewritten(match, full=full)

        settled = _without_own_text(_LINE.sub(rewrite, text))
        return without_unknown_facts(settled)

    def _rewritten(self, match: re.Match[str], *, full: bool) -> str:
        rest, following = _cut(_ESCAPED.sub(_letter, match["rest"]))
        locale = LANGUAGE_EN if match["word"][0] in "Ss" else LANGUAGE_PT
        facts, count = self._facts(rest, locale, full=full)
        before, after = match["before"], match["after"]
        bracketed = before.strip()[:1] in _OPENING and bool(before.strip())
        if not facts:
            if bracketed:
                return following
            kept = before if following or before == '"' else ""
            return f"{kept.rstrip(' ' + chr(9))} {following}".rstrip(" ")
        word = SOURCE_WORDS[locale][min(count, 2) - 1]
        ended = rest.rstrip()[-1:] if rest.rstrip()[-1:] in _END else ""
        line = f"{before}{match['mark'].rstrip('*').removesuffix('<strong>')}"
        line = f"{line}{word}: {facts}{ended}"
        return line + (f" {following}" if following else "") + after


def _cut(rest: str) -> tuple[str, str]:
    """The source line itself and the sentences after it."""
    end = _SENTENCE_END.search(rest)
    if end is None:
        return rest, ""
    return rest[: end.start() + 1], rest[end.end() :]


def _without_own_text(text: str) -> str:
    """``text`` without "segundo o conteúdo fornecido"; the rest starts a sentence."""

    def rewrite(match: re.Match[str]) -> str:
        lead, following = match["lead"], match["next"]
        starts = bool(lead) or match.start() == 0
        if starts:
            return lead + following.upper()
        joins = following.isalnum() or following in "(*<"
        return (" " if joins and following else "") + following

    return _OWN_TEXT.sub(rewrite, text)


__all__ = ["SourceBook"]
