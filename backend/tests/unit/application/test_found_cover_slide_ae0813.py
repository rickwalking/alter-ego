"""Slide 1 with a found photo or a designed cover, in every kind of design.

Gherkin: tests/features/found_covers_ae0813.feature
"""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_cover import (
    SlideCover,
    slide_cover_from_row,
    slide_cover_row,
)
from rag_backend.domain.models.slide_look import PhotoCredit
from tests.support.family_deck import (
    CHOSEN_NAME,
    DeckCase,
    family_deck,
    family_project,
)

pytestmark = pytest.mark.unit
_FILE = "assets/creators/found.webp"
_CREDIT = PhotoCredit(
    author="Ana <Reis>",
    licence="CC BY 4.0",
    page="https://commons.wikimedia.org/wiki/File:Acme.jpg",
)
_PHOTO = SlideCover(asset_id=uuid4(), kind="photo", staged_path=_FILE, photo=_CREDIT)
_DESIGNED = SlideCover(asset_id=uuid4(), kind="designed", staged_path=_FILE)
_SAID = {"pt": "Foto: Ana &lt;Reis&gt;", "en": "Photo: Ana &lt;Reis&gt;"}
_DESIGNS = ("studio news", "studio opinion", "parede_de_numeros")
_OPINION = {
    "content_mode": "pov_news",
    "presentation_policy_version": "pov_hook_v1",
    "hook_asset_id": uuid4(),
    "hook_asset_staged_path": "assets/creators/person.webp",
}


def _project(design: str, cover: SlideCover | None) -> CarouselProject:
    family = design if design in _DESIGNS[2:] else None
    project = replace(family_project(design), visual_template=family, slide_cover=cover)
    return replace(project, **_OPINION) if design == "studio opinion" else project


def _slides(
    project: CarouselProject, language: str = "pt", look: object = None
) -> list[str]:
    deck = family_deck(DeckCase(language=language))
    deck[0] = replace(deck[0], look=look)
    page = run_design(
        project,
        deck,
        template=CarouselTemplateBuilder(),
        language=language,
        strategy_registry=bootstrap_strategies(),
    )
    return page.split('class="ig-post')[1:]


# Scenario Outline: The credit is on slide 1 in the language of the slide
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize("design", _DESIGNS)
def test_the_photo_and_its_credit_are_on_slide_one(design: str, language: str) -> None:
    first, *rest = _slides(_project(design, _PHOTO), language)
    assert _FILE in first
    assert first.count(_SAID[language]) == 1
    assert "CC BY 4.0" in first
    assert "person.webp" not in first
    assert not any(_SAID[language] in slide for slide in rest)


@pytest.mark.parametrize("design", _DESIGNS)
def test_a_designed_cover_names_nobody(design: str) -> None:
    first = _slides(_project(design, _DESIGNED))[0]
    assert _FILE in first
    assert "Foto:" not in first
    assert "person.webp" not in first


# Scenario: Another picture of the editor takes the credit away
@pytest.mark.parametrize("design", _DESIGNS)
@pytest.mark.parametrize(
    "look",
    [
        {"backdrop": {"source": "picture", "picture": CHOSEN_NAME}},
        {"backdrop": {"source": "flat", "color": "#102030"}},
    ],
)
def test_the_credit_goes_with_the_photo(design: str, look: dict[str, object]) -> None:
    first = _slides(_project(design, _PHOTO), look=look)[0]
    assert _SAID["pt"] not in first


def test_a_cover_keeps_its_credit_in_the_database() -> None:
    assert slide_cover_from_row(slide_cover_row(_PHOTO)) == _PHOTO
    assert slide_cover_from_row(slide_cover_row(_DESIGNED)) == _DESIGNED
    row = slide_cover_row(_PHOTO)
    assert row is not None
    for changed in ({"licence": ""}, {"page": "https://elsewhere.test/a"}):
        assert slide_cover_from_row({**row, **changed}) is None
