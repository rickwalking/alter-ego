"""What is known about a source: who published it, who wrote it, when and where. Pure.

Only a page has a reference. Text somebody typed has no address, so it is no source.
An unknown fact is empty and is left out wherever the reference is written.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit

from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_URL
from rag_backend.domain.constants.research_enrichment import SOURCE_TYPE_WEB_SEARCH
from rag_backend.domain.constants.source_reference import (
    COMMON_HOST_PARTS,
    FACT_MAX_CHARS,
    MONTHS_EN,
    SOURCE_KEY_ADDRESS,
    SOURCE_KEY_AUTHOR,
    SOURCE_KEY_CONTENT,
    SOURCE_KEY_PUBLISHED,
    SOURCE_KEY_PUBLISHER,
    SOURCE_KEY_TITLE,
    SOURCE_KEY_TYPE,
)
from rag_backend.domain.source_footer import source_label

_ISO_DAY = re.compile(r"\s*(\d{4})-(\d{2})-(\d{2})(?!\d)")
_DAY_IN_PATH = re.compile(r"/(\d{4})/(\d{1,2})/(\d{1,2})(?=/|$)")
_UNSAFE = re.compile(r"[\"{}\\<>()\[\]|]")
_WEB = ("http://", "https://")
_JOIN = ", "
_MIN_HOST_PART = 4
_ONE_WORD = re.compile(r"\s*\S+\s*")
_OWN_TEXT = "[Text of the author, not a source]\n{text}"
_FROM_PAGE = "[Source: {reference}]\n{text}"
_GIVEN = "[MAIN MATERIAL, given by the person: build the carousel on it]\n{text}"
_FOUND = "[Found by search: use it only to complete the main material]\n{text}"


def clean_fact(raw: object) -> str:
    """A name fit to be shown on one line; empty when it is not a name."""
    if not isinstance(raw, str) or raw.strip().startswith(_WEB):
        return ""
    text = " ".join(_UNSAFE.sub(" ", raw).split())
    return text if len(text) <= FACT_MAX_CHARS else ""


def _day(match: re.Match[str] | None) -> str:
    if match is None:
        return ""
    year, month, day = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return ""


def iso_day(raw: object) -> str:
    """The day a stamp such as ``2026-03-01T10:00Z`` names; empty when it names none."""
    return _day(_ISO_DAY.match(raw)) if isinstance(raw, str) else ""


def day_in_address(url: str) -> str:
    """The full day in the path of a news address; empty without one."""
    return _day(_DAY_IN_PATH.search(urlsplit(url).path))


@dataclass(frozen=True, kw_only=True)
class SourceReference:
    """The known facts of one page; ``published`` is an ISO day."""

    address: str
    title: str = ""
    publisher: str = ""
    author: str = ""
    published: str = ""

    @property
    def site(self) -> str:
        """``openai.com``, or the ``@handle`` of a post."""
        return source_label(self.address)

    def names(self) -> tuple[str, ...]:
        """What a text may call this source."""
        site = self.site
        parts = [
            part
            for part in site.split(".")[:-1]
            if len(part) >= _MIN_HOST_PART and part not in COMMON_HOST_PARTS
        ]
        known = (self.title, self.publisher, self.author, site, *parts)
        return tuple(name for name in known if name)

    def line(self, locale: str, *, full: bool = False) -> str:
        """Who, when and where; ``full`` adds the author and the whole address."""
        who = [self.publisher or self.author]
        if full:
            who = [self.publisher, self.author]
        where = self.address if full else self.site
        known = [each for each in who if each.casefold() != self.site.casefold()]
        facts = (*known, day_text(self.published, locale), where)
        return _JOIN.join(dict.fromkeys(fact for fact in facts if fact))


def day_text(iso: str, locale: str) -> str:
    """``05/03/2026``, or ``March 5, 2026`` in English."""
    if not iso:
        return ""
    day = date.fromisoformat(iso)
    if locale == LANGUAGE_EN:
        return f"{MONTHS_EN[day.month - 1]} {day.day}, {day.year}"
    return f"{day:%d/%m/%Y}"


def is_unread(source: Mapping[str, object]) -> bool:
    """Whether a source is a link nobody has read: its text is only the address."""
    raw = source.get(SOURCE_KEY_CONTENT)
    if not isinstance(raw, str) or _ONE_WORD.fullmatch(raw) is None:
        return False
    is_link = source.get(SOURCE_KEY_TYPE) == SOURCE_TYPE_URL
    return is_link or raw.strip().startswith(_WEB)


def reference_of(source: Mapping[str, object]) -> SourceReference | None:
    """The reference of a source; None for text that came from no page."""
    raw = source.get(SOURCE_KEY_ADDRESS)
    address = raw.strip() if isinstance(raw, str) else ""
    if not address.startswith(_WEB) or not source_label(address):
        return None
    return SourceReference(
        address=address,
        title=clean_fact(source.get(SOURCE_KEY_TITLE)),
        publisher=clean_fact(source.get(SOURCE_KEY_PUBLISHER)),
        author=clean_fact(source.get(SOURCE_KEY_AUTHOR)),
        published=iso_day(source.get(SOURCE_KEY_PUBLISHED)),
    )


def references_of(
    sources: Sequence[Mapping[str, object]],
) -> tuple[SourceReference, ...]:
    """The references of ``sources``, without the texts that have none."""
    found = (reference_of(source) for source in sources)
    return tuple(each for each in found if each is not None)


def labelled_texts(sources: Sequence[Mapping[str, str]], locale: str) -> list[str]:
    """Each source's text under what it is, so nobody has to guess who said it.

    What the person gave is marked as the main material when search found pages too. A
    link nobody could read is left out. Without any page there is nothing to tell apart
    and the texts stay as they are.
    """
    sources = [source for source in sources if not is_unread(source)]
    found = [each.get(SOURCE_KEY_TYPE) == SOURCE_TYPE_WEB_SEARCH for each in sources]
    texts = [source.get(SOURCE_KEY_CONTENT, "") for source in sources]
    if not references_of(sources):
        return texts
    labelled = []
    for source, text in zip(sources, texts, strict=True):
        reference = reference_of(source)
        labelled.append(
            _FROM_PAGE.format(reference=reference.line(locale, full=True), text=text)
            if reference
            else _OWN_TEXT.format(text=text)
        )
    if all(found) or not any(found):
        return labelled
    return [
        (_FOUND if by_search else _GIVEN).format(text=text)
        for by_search, text in zip(found, labelled, strict=True)
    ]


__all__ = [
    "SourceReference",
    "clean_fact",
    "day_in_address",
    "day_text",
    "is_unread",
    "iso_day",
    "labelled_texts",
    "reference_of",
    "references_of",
]
