"""Slides as long as a contract lets its writers make them, and which a family refuses.

Every limit is read from the contract, so a contract with more room or a new family is
tried without a change here.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import product

from rag_backend.application.services.carousel.copy_budget_limits import (
    LimitScope,
    slide_field_limits,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
    Picture,
    Point,
    SlideFamily,
    SlideKind,
)
from rag_backend.domain.constants.carousel import (
    SLIDE_TYPE_CLOSING,
    SLIDE_TYPE_CONTENT,
    SLIDE_TYPE_INTRO,
    SLIDE_TYPE_SUMMARY,
)
from rag_backend.domain.constants.content_mode import CONTENT_MODES
from tests.support.family_texts import LONGEST


def _contracts() -> tuple[str, ...]:
    """The contracts new carousels are made with, one for each set of limits."""
    found = {
        repr(sorted(load_presentation_policy(version).copy_budgets.items())): version
        for version in sorted(map(create_time_policy_version, CONTENT_MODES))
    }
    return tuple(found.values())


CONTRACTS = _contracts()

_SOURCE = "Associação Brasileira das Indústrias de Biscoitos e Massas AB"
_WORDS = {
    language: " ".join(
        text
        for name in ("cover", "table_titles", "table_bodies", "text1", "text2", "text3")
        for text in texts[name]
    ).split()
    for language, texts in LONGEST.items()
}
_LISTS = {
    SLIDE_TYPE_SUMMARY: "summary_points",
    SLIDE_TYPE_CONTENT: "features",
    SLIDE_TYPE_CLOSING: "actions",
}


@dataclass(frozen=True)
class Written:
    """A contract, a language, where its texts start, and their part of each limit."""

    contract: str
    language: str = "pt"
    start: int = 0
    part: float = 1.0


def _text(given: Written, limit: int, turn: int) -> str:
    """Real words, as many letters as the part of ``limit`` says."""
    words = _WORDS[given.language]
    letters = round(limit * given.part)
    at = given.start * 7 + turn * 31
    found = ""
    while len(found) < letters:
        found += words[at % len(words)] + " "
        at += 1
    return found[:letters].strip().ljust(letters, "a").capitalize()


def written(given: Written, slide_type: str, points: int = 0) -> SlideData:
    """A slide of this type as long as its contract allows, with so many points."""
    policy = load_presentation_policy(given.contract)
    limits = {
        each.field: each.max_characters
        for each in slide_field_limits(LimitScope(slide_type), policy)
    }
    name = _LISTS.get(slide_type, "")
    listed = [
        {
            "icon_name": "eye",
            "title": _text(given, limits[f"{name}[].title"], 2 * at + 2),
            "body": _text(given, limits[f"{name}[].body"], 2 * at + 3),
        }
        for at in range(points)
    ]
    return SlideData(
        2,
        slide_type,
        _text(given, limits["heading"], 0),
        _text(given, limits["body"], 1),
        summary_points=listed if slide_type == SLIDE_TYPE_SUMMARY else None,
        features=listed if slide_type != SLIDE_TYPE_SUMMARY and listed else None,
    )


SHAPES = (
    (SLIDE_TYPE_INTRO, 0),
    (SLIDE_TYPE_CONTENT, 0),
    *product((SLIDE_TYPE_SUMMARY, SLIDE_TYPE_CONTENT, SLIDE_TYPE_CLOSING), (3, 4)),
)
"""Every type of slide with texts of a writer, and how many points it may have."""


def _read(slide: SlideData, language: str) -> FamilySlide:
    """The slide as a family gets it, before its place in the deck is known."""
    kind = SlideKind.COVER if slide.slide_type == SLIDE_TYPE_INTRO else SlideKind.TEXT
    listed = slide.summary_points or slide.features or []
    return FamilySlide(
        SlideKind.POINTS if listed else kind,
        slide.heading,
        slide.body,
        points=tuple(Point(str(each["title"]), str(each["body"])) for each in listed),
        language=language,
        number=2,
        total=8,
    )


def _shown(slide: FamilySlide) -> Iterator[FamilySlide]:
    """The slide in each turn, with and without a picture and a source."""
    for turn, picture, source in product(
        range(3), (Picture("images/slide_2.jpg"), None), ("", _SOURCE)
    ):
        yield replace(slide, turn=turn, order=turn + 1, picture=picture, source=source)


def refused(family: SlideFamily, given: Written) -> set[tuple[str, int]]:
    """The shapes of slide that ``family`` has no room for."""
    return {
        (slide_type, points)
        for slide_type, points in SHAPES
        for slide in _shown(_read(written(given, slide_type, points), given.language))
        if not family.draw(slide).fits
    }


__all__ = ["CONTRACTS", "SHAPES", "Written", "refused", "written"]
