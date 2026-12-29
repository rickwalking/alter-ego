"""One carousel with a slide of every kind, to draw with a design family.

The texts are as short as a person writes them or as long as the pipeline allows, in
both languages.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from unittest.mock import patch
from uuid import UUID

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families import deck, reading
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.reading import (
    family_slides,
)
from rag_backend.domain.models import CarouselProject
from tests.support.family_texts import LONGEST, REAL, SHORT, Texts

PICTURE = "images/slide_{}.jpg"
FACE = "images/face.jpg"
LIMITS = {
    "cover": (72, 180),
    "table": (64,),
    "table_titles": (36,) * 4,
    "table_bodies": (90,) * 4,
    "text1": (64, 220),
    "text2": (64, 220),
    "text3": (64, 220),
    "steps": (64,),
    "steps_titles": (32,) * 4,
    "steps_bodies": (100,) * 4,
}
"""How long the pipeline lets each text be."""

_MORE = {"pt": " sem falta e sem pressa", "en": " with care and no rush"}
CHOSEN_NAME = f"{'a' * 32}.jpg"
CHOSEN = f"images/chosen/{CHOSEN_NAME}"
"""A picture a person chose in the editor."""

KINDS = 9
"""Cover, table, three texts, steps, numbers, quote and closing."""


@dataclass(frozen=True)
class DeckCase:
    """Which texts, how many points in the lists, and what a person changed."""

    language: str = "pt"
    longest: bool = False
    points: int = 4
    pictures: bool = True
    list_body: bool = False
    look: Mapping[str, object] | None = None
    sizes: Sequence[Mapping[str, int]] | None = None
    real: bool = False
    source: str = ""


def _filled(text: str, limit: int, language: str) -> str:
    """``text`` with a few words more or less, exactly as long as it may be."""
    return (text + _MORE[language])[:limit].rstrip().ljust(limit, "a")


def _texts(case: DeckCase) -> Texts:
    if case.real:
        return REAL[case.language]
    if not case.longest:
        return SHORT[case.language]
    long = LONGEST[case.language]
    return long | {
        name: tuple(
            _filled(text, limit, case.language)
            for text, limit in zip(long[name], limits, strict=True)
        )
        for name, limits in LIMITS.items()
    }


def _list(titles: tuple[str, ...], bodies: tuple[str, ...]) -> list[dict[str, str]]:
    return [
        {"icon_name": "eye", "title": title, "body": body}
        for title, body in zip(titles, bodies, strict=True)
    ]


def family_deck(case: DeckCase) -> list[SlideData]:
    """The nine slides of ``case``."""
    texts = _texts(case)
    steps = _list(texts["steps_titles"], texts["steps_bodies"])[: case.points]
    table = _list(texts["table_titles"], texts["table_bodies"])[: case.points]
    stats = [
        {"value": value, "label": label}
        for value, label in zip(texts["values"], texts["labels"], strict=True)
    ][: case.points]
    heading, words, author = texts["quote"]
    said = texts["text1"][1] if case.list_body else ""
    over_table = texts.get("table_said", (said,))[0]
    over_steps = texts.get("steps_said", (said,))[0]
    slides = [
        SlideData(1, "intro", *texts["cover"]),
        SlideData(2, "summary", *texts["table"], over_table, summary_points=table),
        SlideData(3, "content", *texts["text1"]),
        SlideData(4, "content", *texts["text2"]),
        SlideData(5, "content", *texts["text3"]),
        SlideData(6, "content", *texts["steps"], over_steps, features=steps),
        SlideData(
            7,
            "content",
            *texts["numbers"],
            over_table if case.real else "",
            stats=stats,
        ),
        SlideData(
            8,
            "content",
            heading,
            over_steps if case.real else "",
            insight={"quote": words, "name": author},
        ),
        SlideData(9, "cta", "", "", closing_line=texts["closing"][0]),
    ]
    sizes = case.sizes or [None] * len(slides)
    return [
        replace(
            slide,
            look=case.look,
            text_sizes=None if own is None else {case.language: dict(own)},
        )
        for slide, own in zip(slides, sizes, strict=True)
    ]


def family_project(name: str) -> CarouselProject:
    """A carousel drawn by the family ``name`` and signed by its creator."""
    return CarouselProject(
        id=UUID("00000000-0000-4000-8000-000000000792"),
        topic="Bolo de fubá",
        audience="Quem cozinha",
        niche="Culinária",
        title="Bolo de fubá",
        creator_name="Dona Célia",
        creator_handle="donacelia.bolos",
        creator_avatar_url=FACE,
        presentation_policy_version="hero_lower_third_v5",
        slide_count=KINDS,
        visual_template=name,
    )


def _with_source(name: str) -> Callable[..., list[FamilySlide]]:
    """The slides as they are read, each but the last with a source called ``name``."""

    def read(*given: object) -> list[FamilySlide]:
        slides = family_slides(*given)
        return [*(replace(each, source=name) for each in slides[:-1]), slides[-1]]

    return read


def draw_family(name: str, case: DeckCase, *, editing: bool = False) -> str:
    """The page of the family ``name`` for ``case``."""
    project = replace(family_project(name), language=case.language)
    pictured = None if case.pictures else frozenset[int]()
    with (
        patch.object(reading, "artwork_slide_numbers", return_value=pictured),
        patch.object(deck, "family_slides", _with_source(case.source)),
    ):
        return run_design(
            project,
            family_deck(case),
            template=CarouselTemplateBuilder(),
            language=case.language,
            editing=editing,
        )


def draw_slides(name: str, slides: list[SlideData]) -> str:
    """The page of the family ``name`` for ``slides``."""
    project = family_project(name)
    with patch.object(reading, "artwork_slide_numbers", return_value=None):
        return run_design(project, slides, template=CarouselTemplateBuilder())


__all__ = [
    "CHOSEN",
    "CHOSEN_NAME",
    "FACE",
    "KINDS",
    "PICTURE",
    "DeckCase",
    "draw_family",
    "draw_slides",
    "family_deck",
    "family_project",
]
