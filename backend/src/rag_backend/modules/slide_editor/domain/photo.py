"""A photo of others that may be put on a slide, and which licences allow it.

A slide cuts a photo and writes over it, and a company may earn with it. So a licence
must allow changes and commercial use, and must ask for no more than the author's name:
one that asks for the same licence on the slide is left out.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from pydantic import ValidationError

from rag_backend.domain.models.slide_look import AUTHOR_MAX_CHARS, PhotoCredit

_ATTRIBUTION = re.compile(r"CC BY \d\.\d(?: [a-z-]{2,8})?")
_WITHOUT_DUTIES = ("CC0", "Public domain")
_HIDDEN = re.compile(
    r"<(style|script)\b.*?</\1>|<(\w+)[^>]*display:\s*none[^>]*>.*?</\2>",
    re.IGNORECASE | re.DOTALL,
)
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")
_LEAST = (720, 900)
"""A smaller photo would be blurred on a slide."""


@dataclass(frozen=True)
class PhotoFile:
    """Where a photo is, its type and its size in pixels."""

    address: str
    mime: str
    size: tuple[int, int]


@dataclass(frozen=True)
class Photo:
    """A photo that may be used: ``title`` names it in the library it is from."""

    title: str
    credit: PhotoCredit
    small: str
    file: PhotoFile


@dataclass(frozen=True)
class PhotoTerms:
    """What a library says of a photo, as it says it."""

    author: str
    wanted_credit: str
    licence: str
    page: str


def plain_words(markup: str) -> str:
    """What a reader sees of ``markup``, on one line."""
    seen = _TAG.sub(" ", _HIDDEN.sub(" ", markup))
    return _SPACE.sub(" ", html.unescape(seen)).strip()


def credit_for(terms: PhotoTerms) -> PhotoCredit | None:
    """The credit to put on the slide; None when the photo may not be used.

    A name that does not fit is only cut where the licence asks for none.
    """
    licence = plain_words(terms.licence)
    free = licence in _WITHOUT_DUTIES
    if not free and _ATTRIBUTION.fullmatch(licence) is None:
        return None
    author = plain_words(terms.wanted_credit) or plain_words(terms.author)
    if free:
        author = _cut(author) or "Wikimedia Commons"
    try:
        return PhotoCredit(author=author, licence=licence, page=terms.page)
    except ValidationError:
        return None


def _cut(author: str) -> str:
    if len(author) <= AUTHOR_MAX_CHARS:
        return author
    return f"{author[: AUTHOR_MAX_CHARS - 1].rstrip()}…"


def is_large_enough(size: tuple[int, int]) -> bool:
    """Whether a photo is sharp on a slide."""
    return all(own >= least for own, least in zip(size, _LEAST, strict=True))


__all__ = [
    "Photo",
    "PhotoFile",
    "PhotoTerms",
    "credit_for",
    "is_large_enough",
    "plain_words",
]
