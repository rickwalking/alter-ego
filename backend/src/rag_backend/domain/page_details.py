"""Who published a page, who wrote it and when, as the page itself says. Pure.

Read from the page's ``<meta>`` tags and its JSON-LD data. A fact the page does not give
is empty: nothing is guessed from its text.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from html.parser import HTMLParser

from rag_backend.domain.source_reference import clean_fact, iso_day

_META = "meta"
_SCRIPT = "script"
_JSON_LD = "application/ld+json"
_NAME_KEYS = ("property", "name", "itemprop")
_PUBLISHER_NAMES = ("og:site_name", "application-name")
_AUTHOR_NAMES = ("author", "article:author", "parsely-author", "dc.creator")
_DATE_NAMES = (
    "article:published_time",
    "datepublished",
    "date",
    "pubdate",
    "parsely-pub-date",
    "dc.date",
)
_GENERATOR = "generator"
_WIKI = "mediawiki"
_LD_PUBLISHER = "publisher"
_LD_AUTHOR = "author"
_LD_DATE = "datePublished"
_LD_NAME = "name"
_AUTHORS_SHOWN = 2
_AUTHOR_JOIN = " & "
_MAX_DEPTH = 6


@dataclass(frozen=True, kw_only=True)
class PageDetails:
    """The facts a page gives about itself; empty when it does not."""

    publisher: str = ""
    author: str = ""
    published: str = ""


@dataclass(frozen=True, kw_only=True)
class ReadPage:
    """The text of a page and the facts it gives about itself."""

    text: str
    details: PageDetails = PageDetails()


class _Head(HTMLParser):
    """Collects the meta values, first one kept, and the JSON-LD blocks."""

    def __init__(self) -> None:
        super().__init__()
        self.meta: dict[str, str] = {}
        self.data: list[str] = []
        self._in_data = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        given = {key: value or "" for key, value in attrs}
        self._in_data = tag == _SCRIPT and given.get("type", "").lower() == _JSON_LD
        if self._in_data:
            self.data.append("")
        if tag != _META or not given.get("content"):
            return
        for key in _NAME_KEYS:
            if given.get(key):
                self.meta.setdefault(given[key].lower(), given["content"])

    def handle_endtag(self, tag: str) -> None:
        self._in_data = self._in_data and tag != _SCRIPT

    def handle_data(self, data: str) -> None:
        if self._in_data:
            self.data[-1] += data


def _objects(value: object, depth: int = 0) -> Iterator[Mapping[str, object]]:
    """Every object of a JSON-LD block, the outer ones first."""
    if depth > _MAX_DEPTH:
        return
    if isinstance(value, Mapping):
        yield value
        for inner in value.values():
            yield from _objects(inner, depth + 1)
    elif isinstance(value, list):
        for inner in value:
            yield from _objects(inner, depth + 1)


def _named(value: object) -> str:
    """The name of a person or organisation, of at most two of them."""
    if isinstance(value, list):
        names = [name for name in map(_named, value) if name]
        return clean_fact(_AUTHOR_JOIN.join(names[:_AUTHORS_SHOWN]))
    return clean_fact(value.get(_LD_NAME) if isinstance(value, Mapping) else value)


def _article(blocks: list[str]) -> PageDetails:
    """What the JSON-LD says: the first object with a day of publication."""
    for block in blocks:
        try:
            parsed: object = json.loads(block)
        except (ValueError, RecursionError):
            continue
        for each in _objects(parsed):
            published = iso_day(each.get(_LD_DATE))
            if published:
                return PageDetails(
                    publisher=_named(each.get(_LD_PUBLISHER)),
                    author=_named(each.get(_LD_AUTHOR)),
                    published=published,
                )
    return PageDetails()


def read_page_details(html: str) -> PageDetails:
    """The publisher, author and day ``html`` states.

    A wiki page is written by many people and never done: its data has the day the page
    was created and "contributors", which say nothing about the text. It has neither.
    """
    head = _Head()
    head.feed(html)
    names = [clean_fact(head.meta.get(name)) for name in _PUBLISHER_NAMES]
    if head.meta.get(_GENERATOR, "").lower().startswith(_WIKI):
        return PageDetails(publisher=next(filter(None, names), ""))
    article = _article(head.data)
    authors = [clean_fact(head.meta.get(name)) for name in _AUTHOR_NAMES]
    days = [iso_day(head.meta.get(name)) for name in _DATE_NAMES]
    return PageDetails(
        publisher=next(filter(None, names), "") or article.publisher,
        author=article.author or next(filter(None, authors), ""),
        published=article.published or next(filter(None, days), ""),
    )


__all__ = ["PageDetails", "ReadPage", "read_page_details"]
