"""How a company's slides look: its accent, its labels, and who keeps an older look.

Gherkin: tests/features/company_looks_and_sources_ae0825.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.etiqueta import library
from rag_backend.application.services.carousel_template.families.brand import (
    Brand,
    brand_from,
    brand_of,
)
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.application.services.carousel_template.readable_color import (
    contrast_of,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import (
    BusinessProfile,
    bootstrap,
    carousel_profile,
    new_studio_key,
)
from rag_backend.modules.business_profile.domain.snapshot import freeze
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.company_families import (
    PALETTES,
    company_profile,
    company_project,
    draw_company,
)
from tests.support.family_deck import DeckCase, family_project
from tests.support.served_companies import serve_companies
from tests.support.studio_company import ANSWERS

_WALL, _FILM = "parede_de_numeros", "legenda_de_filme"
_CHOSEN = {
    "mango": ("#4a1942", "#ff9f1c"),
    "teal": ("#1f3a5f", "#7fd6cf"),
    "yellow": ("#1b1b1b", "#ffe14d"),
}
_EARLIER = {
    _WALL: {"--green": "#4a1942", "--mint": "#d7ccd5", "--hot": "#d27e26"},
    _FILM: {"--yellow": "#e0a567", "--lines": "#fbfafb", "--foot": "#44283f"},
}
every_choice = pytest.mark.parametrize("chosen", _CHOSEN)


def _profile(chosen: str, monkeypatch: pytest.MonkeyPatch) -> BusinessProfile:
    main, accent = _CHOSEN[chosen]
    key = new_studio_key()
    serve_companies(monkeypatch, key)
    answers = {**ANSWERS, "colors": {"main": main, "accent": accent}}
    return studio_profile(key, StudioAnswers.model_validate(answers))


def _as_before(project: CarouselProject, profile: BusinessProfile) -> CarouselProject:
    """The same carousel, stored before the designs had a second edition."""
    return replace(project, business_profile_snapshot=freeze(profile))


def _brand(project: CarouselProject) -> Brand:
    found = brand_of(project)
    assert found is not None
    return found


# Scenario: The wall of numbers draws the accent as it is
@every_choice
def test_the_wall_draws_the_chosen_accent(
    chosen: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = company_project(_WALL, _profile(chosen, monkeypatch))
    tones = FAMILIES[_WALL].tones(_brand(project))
    assert tones["--hot"] == _CHOSEN[chosen][1]
    assert contrast_of(tones["--ink"], tones["--hot"]) >= 4.5
    assert contrast_of(tones["--hot"], tones["--green"]) >= 3
    page = draw_company(project, DeckCase("pt", real=True))
    assert page.count(f"--hot:{_CHOSEN[chosen][1]}") == 1


# Scenario: The film shows the accent
@every_choice
def test_the_film_shows_the_chosen_accent(
    chosen: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = company_project(_FILM, _profile(chosen, monkeypatch))
    tones = FAMILIES[_FILM].tones(_brand(project))
    accent = _CHOSEN[chosen][1]
    shown = ("--card", "--lines", "--foot", "--yellow")
    assert {name: tones[name] for name in shown} == dict.fromkeys(shown, accent)


# Scenario: The film shows the accent
@pytest.mark.parametrize("colors", [*PALETTES, "#808080", "#000000", "#ffffff"])
def test_every_text_of_the_film_can_be_read(colors: str) -> None:
    own = (
        brand_from([colors])
        if colors.startswith("#")
        else brand_from(company_profile(colors).visual.palette.values())
    )
    tones = FAMILIES[_FILM].tones(own)
    for text, ground in (
        ("--on-card", "--card"),
        ("--on-foot", "--foot"),
        ("--cream", "--dark"),
        ("--yellow", "--black"),
    ):
        assert contrast_of(tones[text], tones[ground]) >= 4.5


# Scenario: An almost white accent stays apart from the soft colour
def test_an_almost_white_accent_has_darker_shapes_beside_it() -> None:
    own = replace(brand_from(["#3a2a55", "#f7e7f0"]), own="#f7e7f0")
    tones = FAMILIES[_WALL].tones(own)
    assert tones["--hot"] == "#f7e7f0"
    assert contrast_of(tones["--mint"], tones["--hot"]) >= 1.4
    assert contrast_of(tones["--mint"], tones["--green"]) >= 7


# Scenario: A carousel that exists already keeps its look
@pytest.mark.parametrize("family", _EARLIER)
def test_an_earlier_carousel_keeps_its_colors(
    family: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    profile = _profile("mango", monkeypatch)
    project = _as_before(company_project(family, profile), profile)
    tones = FAMILIES[family].tones(_brand(project))
    assert {name: tones[name] for name in _EARLIER[family]} == _EARLIER[family]


# Scenario: A new carousel of a company gets the new look
def test_a_new_carousel_stores_the_edition(monkeypatch: pytest.MonkeyPatch) -> None:
    profile = _profile("mango", monkeypatch)
    project = replace(family_project(_FILM), content_mode="educational")
    bootstrap.carousel_profiles().stamp(project, profile)
    assert carousel_profile(project).visual.edition == 2
    assert profile.visual.edition is None
    assert "edition" not in str(freeze(profile))


# Scenario: A new carousel of a company gets the new look
def test_the_personal_studio_stores_no_edition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch)
    project = family_project(_FILM)
    bootstrap.carousel_profiles().stamp(project)
    assert "edition" not in str(project.business_profile_snapshot)


def _last_slide(language: str, *texts: str) -> list[SlideData]:
    visual = {"object": "label", "labels": [{"pt": t, "en": t} for t in texts]}
    return [SlideData(1, "cta", "", "", closing_line="Siga.", visual=visual)]


def _fields(page: str) -> list[str]:
    return re.findall(r'class="field"[^>]*>([^<]*)<', page)


def _drawn(
    slides: list[SlideData], language: str = "pt", *, earlier: bool = False
) -> str:
    profile = company_profile()
    project = company_project(None, profile)
    if earlier:
        project = _as_before(project, profile)
    template = CarouselTemplateBuilder()
    return run_design(project, slides, template=template, language=language)


# Scenario: "To" is said once
@pytest.mark.parametrize(
    ("language", "first", "printed"),
    [
        ("pt", "Para o autônomo", []),
        ("pt", "Pra quem dirige", []),
        ("pt", "Paraense", ["para"]),
        ("pt", "quem precisa", ["para"]),
        ("en", "For the driver", []),
        ("en", "who needs", ["to"]),
    ],
)
def test_the_label_says_to_once(
    monkeypatch: pytest.MonkeyPatch, language: str, first: str, printed: list[str]
) -> None:
    serve_companies(monkeypatch)
    slides = _last_slide(language, first, "da família")
    assert _fields(_drawn(slides, language)) == printed


# Scenario: No empty label on a company's own design
# Scenario: A carousel that exists already keeps its look
def test_only_a_written_label_is_drawn(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)
    visual = {"object": "folder", "labels": [{"pt": "Laudos", "en": "Reports"}]}
    slides = [SlideData(1, "content", "Título", "Texto.", visual=visual)]
    now, before = _drawn(slides), _drawn(slides, earlier=True)
    assert "Laudos" in now
    assert "Laudos" in before
    assert _fields(now) == []
    assert _fields(before) == ["nome"]
    last = _last_slide("pt", "Para o autônomo", "da família")
    assert _fields(_drawn(last, earlier=True)) == ["para"]


# Scenario: No empty label on a company's own design
def test_a_second_text_gets_its_label() -> None:
    item = library.DrawnObject("folder", ("Laudos", "Ana"))
    drawn = library.draw_object(item, "pt")
    assert "Ana" in drawn
    assert _fields(drawn) == ["nome"]
