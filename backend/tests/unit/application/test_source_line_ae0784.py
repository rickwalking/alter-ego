"""The source a slide names, as it is drawn, offered and kept.

Gherkin: tests/features/studio_modes_ae0784.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
    slide_with_copy,
)
from rag_backend.application.services.carousel.types import unpack_extras
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.citations import clean_citation, source_line
from rag_backend.modules.slide_editor.application.checks import (
    slide_issues,
    text_limits,
)
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from rag_backend.modules.slide_editor.application.work import (
    accept,
    fingerprint,
    work_from_records,
)
from rag_backend.modules.slide_editor.domain.models import SlideWork
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

LINE, CITED = "source_line", 3
CITATION = {"source_id": "S2", "label": "Museu Nacional"}


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None = None, layout: str | None = None) -> EditorDeck:
    project = new_project(company)
    project.status = "completed"
    if layout:
        project.slide_layout_strategy = layout
    rows = slide_rows(project)
    if company is None:
        row = rows[CITED - 1]
        row.extras = {**(row.extras or {}), "citation": dict(CITATION)}
    return open_deck(CarouselSource(project, rows, {}))


def _named(deck: EditorDeck, names: dict[str, str]) -> tuple[SlideWork, ...]:
    slide = deck.current.slides[CITED - 1]
    texts = {language: {LINE: name} for language, name in names.items()}
    return accept(deck.current.slides, [replace(slide, texts=texts, approved=False)])


def _page(deck: EditorDeck, slides: tuple[SlideWork, ...], language: str) -> str:
    return Painter(deck, bootstrap_strategies()).final_page(slides, language)


# Scenario: The slide shows its source
@pytest.mark.parametrize(
    "layout",
    ["hero_content", "numbered_list", "feature_grid", "stat_card_grid", "statement"],
)
@pytest.mark.parametrize(("language", "lead"), [("pt", "Fonte:"), ("en", "Source:")])
def test_the_source_is_drawn_once(layout: str, language: str, lead: str) -> None:
    deck = _deck(layout=layout)
    page = _page(deck, deck.current.slides, language)
    assert page.count(f"{lead} Museu Nacional") == 1
    assert page.count('class="slide-source"') == 1


# Scenario: The slide shows its source
def test_a_deck_without_a_source_has_no_line() -> None:
    project = new_project(None)
    project.status = "completed"
    deck = open_deck(CarouselSource(project, slide_rows(project), {}))
    assert "slide-source" not in _page(deck, deck.current.slides, "pt")


# Scenario: The source is edited like the other texts
def test_only_the_cited_slide_offers_its_source() -> None:
    deck = _deck()
    offered = [
        slide.index for slide in deck.current.slides if LINE in slide.texts["pt"]
    ]
    assert offered == [CITED]
    drawing = Painter(deck, bootstrap_strategies()).drawing(
        deck.current.slides, "pt", "/f/"
    )
    assert drawing.page.count(f'data-edit="{LINE}"') == 1
    assert text_limits(deck)[CITED]["pt"][LINE].max_characters == 60


# Scenario: The source is edited like the other texts
def test_work_kept_before_stays_open() -> None:
    deck = _deck()
    before = work_from_records(deck.records, approved=True)
    assert deck.current.based_on == fingerprint(before)
    assert deck.current.settled(before) == deck.current.slides
    assert deck.records_of(deck.current.slides) == list(deck.records)


# Scenario: The source is edited like the other texts
def test_another_name_is_kept_and_drawn() -> None:
    deck = _deck()
    slides = _named(deck, {"pt": "Museu do Rio", "en": "Rio Museum"})
    assert "Fonte: Museu do Rio" in _page(deck, slides, "pt")
    assert "Source: Rio Museum" in _page(deck, slides, "en")
    row = slide_rows(deck.project)[CITED - 1]
    row.extras = {**(row.extras or {}), "citation": dict(CITATION)}
    written = slide_with_copy(row, deck.records_of(slides)[CITED - 1])
    assert unpack_extras(written).citation == {
        "source_id": "S2",
        "label": "Museu do Rio",
        "label_en": "Rio Museum",
    }
    again = localized_from_slides([written])[0]["citation"]
    assert source_line(again, "en") == "Rio Museum"


# Scenario: The source is edited like the other texts
@pytest.mark.parametrize(
    ("name", "code"),
    [("", "source_line_empty"), ("M" * 61, "source_line_too_long")],
)
def test_a_name_that_cannot_be_stored_is_held(name: str, code: str) -> None:
    deck = _deck()
    slides = _named(deck, {"pt": name})
    found = {
        (each.code, each.slide_index, each.locale, each.field, each.blocking)
        for each in slide_issues(deck, slides)
    }
    assert (code, CITED, "pt", LINE, True) in found
    assert deck.records_of(slides)[CITED - 1]["citation"] == CITATION


# Scenario: A company's checked source stays as it was checked
def test_a_company_does_not_rewrite_its_source() -> None:
    deck = _deck(TEST_COMPANY)
    assert not any(
        LINE in own for slide in deck.current.slides for own in slide.texts.values()
    )
    assert deck.records_of(deck.current.slides) == list(deck.records)


# Scenario: The slide shows its source
@pytest.mark.parametrize("english", ["", "x" * 61, 7])
def test_an_unusable_english_name_falls_back(english: object) -> None:
    assert clean_citation({**CITATION, "label_en": english}) == CITATION
    assert source_line(CITATION, "en") == "Museu Nacional"
    assert source_line(None, "pt") is None
