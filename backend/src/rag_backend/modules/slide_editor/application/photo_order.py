"""The order in which the photos of several libraries are shown."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from enum import IntEnum

from rag_backend.modules.slide_editor.application.photo_print import (
    SmallPhoto,
    are_one_photo,
)
from rag_backend.modules.slide_editor.domain.photo import Photo, PhotoSource
from rag_backend.modules.slide_editor.domain.photo_words import PhotoWords

_PACE = {PhotoSource.NASA: 3, PhotoSource.CLEVELAND: 3}
"""A library about one field comes up more seldom than one about everything."""
_DRAWN = re.compile(
    r"\b(?:icon|logo|symbol|diagram|map|chart|graph|timeline|infographic|advert|stamp"
    r"|coat of arms|bras[aã]o|[ií]cone|mapa|gr[aá]fico|diagrama)s?\b",
    re.IGNORECASE,
)
_DRAWN_TYPE = "image/png"
"""Cameras do not write it: most of these files are drawings and screens."""
_IMAGINED = re.compile(r"\bartist\W?s? (?:concept|impression|rendering)", re.IGNORECASE)
_NUMBER = re.compile(r"\s*\d+")
_SAME_NAME = 2
"""How many photos of one library may have the same name: series look alike."""


@dataclass(frozen=True)
class ShownPhoto:
    """A photo with the library it is from and a small copy to look at."""

    source: PhotoSource
    photo: Photo
    small: SmallPhoto


class _Place(IntEnum):
    """How well a photo fits what was looked for; the best first."""

    FITS = 0
    UNSAID = 1
    """Found with the words, but it does not say them."""
    OWN_WORD_ONLY = 2
    """Often a namesake: "Casa Batlló" for "casa"."""
    DRAWN = 3
    """Only a sign for the thing."""
    OTHER_FIELD = 4
    """The word in a library of one field, for something else: "House Hearing"."""


_Ranked = tuple[tuple[_Place, bool, int], ShownPhoto]


def in_order(
    found: Mapping[PhotoSource, Sequence[ShownPhoto]],
    words: PhotoWords,
    *,
    is_mixed: bool,
) -> tuple[ShownPhoto, ...]:
    """The libraries in turn, photos that fit the words first, each photo once.

    A library that a person chose alone (not ``is_mixed``) keeps its own order among
    the photos that say the words.
    """
    rank = _ranks if is_mixed else _ranks_alone
    ranked = sorted(
        (
            (place, order, shown)
            for order, photos in enumerate(found.values())
            for place, shown in rank(_without_series(photos), words)
        ),
        key=lambda each: each[:2],
    )
    kept: list[ShownPhoto] = []
    for *_, shown in ranked:
        if not any(
            are_one_photo(shown.small.print, other.small.print) for other in kept
        ):
            kept.append(shown)
    return tuple(kept)


def _ranks(photos: Sequence[ShownPhoto], words: PhotoWords) -> Iterator[_Ranked]:
    """Each photo of a library with its rank among those of all libraries.

    After the first ones of a numbered series come the other photos that fit as well.
    """
    seen: Counter[str] = Counter()
    for at, shown in enumerate(photos):
        series = _NUMBER.sub("", shown.photo.name)
        seen[series] += 1
        is_more = seen[series] > _SAME_NAME
        rank = at * _PACE.get(shown.source, 1)
        yield (_place(shown, words), is_more, rank), shown


def _ranks_alone(photos: Sequence[ShownPhoto], words: PhotoWords) -> Iterator[_Ranked]:
    """Each photo of the only library, those that say the words first."""
    for at, shown in enumerate(photos):
        says = words.are_in(shown.photo.about) and not is_drawn(shown.photo)
        yield (_Place.FITS if says else _Place.UNSAID, False, at), shown


def _place(shown: ShownPhoto, words: PhotoWords) -> _Place:
    about = shown.photo.about
    if shown.source in _PACE and not words.are_subject_of(about):
        return _Place.OTHER_FIELD
    if is_drawn(shown.photo) or _IMAGINED.search(about):
        return _Place.DRAWN
    if not words.are_in(about):
        return _Place.UNSAID
    return _Place.OWN_WORD_ONLY if words.are_only_own_in(about) else _Place.FITS


def is_drawn(photo: Photo) -> bool:
    """Whether its type or its name says that it is a drawing, a chart or a sign."""
    return photo.file.mime == _DRAWN_TYPE or _DRAWN.search(photo.name) is not None


def _without_series(photos: Sequence[ShownPhoto]) -> list[ShownPhoto]:
    """The first photos of each name."""
    seen: Counter[str] = Counter()
    kept: list[ShownPhoto] = []
    for shown in photos:
        seen[shown.photo.name] += 1
        if seen[shown.photo.name] <= _SAME_NAME:
            kept.append(shown)
    return kept


__all__ = ["ShownPhoto", "in_order", "is_drawn"]
