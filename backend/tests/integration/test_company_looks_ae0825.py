"""A company's slides in a real browser: what is read, and an added text in the way.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/company_looks_and_sources_ae0825.feature
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external import playwright_unreadable_text as reading
from rag_backend.infrastructure.external.playwright_export import _prepare_page
from rag_backend.infrastructure.external.playwright_moved_parts import misplaced_slides
from rag_backend.modules.business_profile import new_studio_key
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.company_families import company_project, draw_company
from tests.support.family_deck import KINDS, DeckCase, family_deck
from tests.support.family_pages import family_page, put_pictures
from tests.support.served_companies import serve_companies
from tests.support.studio_company import ANSWERS

pytestmark = pytest.mark.integration

_SLIDE = ".ig-slide-inner"
_MANGO = ("#4a1942", "#ff9f1c")
_COLORS = (
    _MANGO,
    ("#123524", "#1f6f43"),
    ("#3a2a55", "#f7e7f0"),
    ("#222222", "#e30613"),
)
_SENTENCE = "Fale com a gente antes de contratar"


def _project(
    family: str, colors: tuple[str, str], patch: pytest.MonkeyPatch
) -> CarouselProject:
    key = new_studio_key()
    serve_companies(patch, key)
    main, accent = colors
    answers = {**ANSWERS, "colors": {"main": main, "accent": accent}}
    return company_project(
        family, studio_profile(key, StudioAnswers.model_validate(answers))
    )


# Scenario: The wall of numbers draws the accent as it is
# Scenario: The film shows the accent
@pytest.mark.parametrize("family", ["parede_de_numeros", "legenda_de_filme"])
@pytest.mark.parametrize("colors", _COLORS)
@pytest.mark.parametrize("language", ["pt", "en"])
async def test_every_text_is_read(
    family: str,
    colors: tuple[str, str],
    language: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    put_pictures(tmp_path)
    config = ExportConfig(template=family)
    project = _project(family, colors, monkeypatch)
    html = draw_company(project, DeckCase(language, longest=language == "en"))
    async with family_page(html, tmp_path, config) as page:
        await _prepare_page(page, config)
        every = list(range(1, KINDS + 1))
        styled = reading.StyledPage(html, recolored=every, moved=[], config=config)
        assert await reading._judged(page, styled, _SLIDE) == frozenset()


# Scenario: An added text that leaves the slide is reported
# Scenario: An added text that cannot be seen is reported
@pytest.mark.parametrize(
    ("place", "color", "misplaced", "unreadable"),
    [
        ({"x": 0, "y": 900}, "#ffffff", False, False),
        ({"x": 800, "y": 900}, "#ffffff", True, False),
        ({"x": 0, "y": 900}, "#4a1942", False, True),
    ],
)
async def test_an_added_text_is_judged_where_it_lies(
    place: dict[str, int],
    color: str,
    misplaced: bool,
    unreadable: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    family = "parede_de_numeros"
    look = {
        "moves": {"added[0]": place},
        "texts": {"pt": {"added[0].title": {"color": color}}},
    }
    added = [{"title": _SENTENCE, "body": ""}]
    slide = replace(family_deck(DeckCase())[7], added=added, look=look)
    project = _project(family, _MANGO, monkeypatch)
    html = run_design(
        project, [slide], template=CarouselTemplateBuilder(), language="pt"
    )
    config = ExportConfig(template=family)
    async with family_page(html, tmp_path, config) as page:
        await _prepare_page(page, config)
        found = bool(await misplaced_slides(page, _SLIDE))
        styled = reading.StyledPage(html, recolored=[1], moved=[1], config=config)
        hidden = bool(await reading._judged(page, styled, _SLIDE))
    assert (found, hidden) == (misplaced, unreadable)
