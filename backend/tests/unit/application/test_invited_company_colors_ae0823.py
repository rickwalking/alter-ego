"""The new designs in the colours of a company set up through an invitation.

Its profile is made from the answers by the code that does it for a real one, so it also
holds the darker shades of the accent that are for the texts of another design.

Gherkin: tests/features/o_vale_acende_ae0821.feature
"""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from rag_backend.application.services.carousel_template.families.brand import (
    are_alike,
    brand_of,
)
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import new_studio_key
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.colors import contrast
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.company_families import company_project, draw_company
from tests.support.family_deck import DeckCase
from tests.support.served_companies import serve_companies
from tests.support.studio_company import ANSWERS

_CHOSEN = {
    "mango": ("#4a1942", "#ff9f1c"),
    "teal": ("#1f3a5f", "#7fd6cf"),
    "yellow": ("#1b1b1b", "#ffe14d"),
}
_LOUD = {
    "o_vale_acende": ("--sun", "--glow"),
    "a_rua_abre": ("--sun", "--plate", "--glow"),
    "eco": ("--sky",),
}
"""What each design paints in the accent: sky, awnings, doors, signs and lit windows."""

_WRITTEN = {
    "o_vale_acende": (("--on-sun", "--sun"),),
    "a_rua_abre": (("--on_plate", "--plate"), ("--on_pale", "--pale")),
    "eco": (("--ink", "--sky"),),
}


def _invited(
    family: str, chosen: str, monkeypatch: pytest.MonkeyPatch
) -> CarouselProject:
    main, accent = _CHOSEN[chosen]
    key = new_studio_key()
    serve_companies(monkeypatch, key)
    answers = {**ANSWERS, "colors": {"main": main, "accent": accent}}
    profile = studio_profile(key, StudioAnswers.model_validate(answers))
    return company_project(family, profile)


def _tones(project: CarouselProject, family: str) -> Mapping[str, str]:
    brand = brand_of(project)
    assert brand is not None
    return FAMILIES[family].tones(brand)


# Scenario: The accent that was chosen is the one that is drawn
@pytest.mark.parametrize("chosen", _CHOSEN)
@pytest.mark.parametrize("family", _LOUD)
def test_the_chosen_accent_is_drawn_as_it_is(
    family: str, chosen: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = _invited(family, chosen, monkeypatch)
    accent = _CHOSEN[chosen][1]
    tones = _tones(project, family)
    assert {name: tones[name] for name in _LOUD[family]} == dict.fromkeys(
        _LOUD[family], accent
    )
    for text, ground in _WRITTEN[family]:
        assert contrast(tones[text], tones[ground]) >= 4.5
    page = draw_company(project, DeckCase("pt", real=True))
    assert page.count(f"{_LOUD[family][0]}:{accent}") == 1


# Scenario: The accent that was chosen is the one that is drawn
@pytest.mark.parametrize("chosen", _CHOSEN)
@pytest.mark.parametrize("family", ["o_vale_acende", "a_rua_abre"])
def test_soft_walls_do_not_look_like_the_accent(
    family: str, chosen: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    tones = _tones(_invited(family, chosen, monkeypatch), family)
    assert not are_alike(tones["--pale"], tones["--sun"])
    assert not are_alike(tones["--paper"], tones["--sun"])
