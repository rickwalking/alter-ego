"""A text a person made larger or smaller, on every template and in the final files.

Gherkin: tests/features/slide_editor_ae0710.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.artifact_build_types import (
    _hashed_extras,
)
from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
    slide_with_copy,
)
from rag_backend.application.services.carousel.presentation_review_edits import (
    merge_localized_slide_edits,
)
from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    font_file,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.text_sizes import clean_text_sizes, size_factor
from rag_backend.modules.slide_editor.application.deck import (
    CarouselSource,
    EditorDeck,
    open_deck,
)
from rag_backend.modules.slide_editor.application.drawing import Painter
from rag_backend.modules.slide_editor.domain.models import SlideWork
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, review_state, slide_rows

pytestmark = pytest.mark.unit

STUDIOS = (None, TEST_COMPANY)
_EDITED = re.compile(r'data-edit="([^"]+)"')
_TEXT = re.compile(r'<slide-text data-edit="[^"]+">(.*?)</slide-text>', re.DOTALL)
_FILES = "/files/"


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(company: str | None, *, finished: bool = True) -> EditorDeck:
    project = new_project(company)
    if finished:
        project.status = "completed"
        return open_deck(CarouselSource(project, slide_rows(project), {}))
    return open_deck(CarouselSource(project, (), review_state(company)))


def _painter(deck: EditorDeck) -> Painter:
    return Painter(deck, bootstrap_strategies())


def _sized(deck: EditorDeck, path: str, step: int) -> list[SlideWork]:
    slides = list(deck.current.slides)
    sizes = {"pt": {path: step}}
    slides[2] = replace(slides[2], sizes=sizes)
    return slides


# Scenario: A carousel nobody edited
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize("language", ["pt", "en"])
def test_the_drawing_is_the_final_page_with_its_texts_marked(
    company: str | None, language: str
) -> None:
    deck = _deck(company)
    painter = _painter(deck)
    final = painter.final_page(deck.current.slides, language)
    assert "data-edit" not in final
    drawn = painter.drawing(deck.current.slides, language, _FILES).page
    unmarked = _TEXT.sub(r"\1", drawn)
    assert "slide-text" not in unmarked
    assert re.findall(r">([^<>]+)<", unmarked[unmarked.index("</head>") :]) == (
        re.findall(r">([^<>]+)<", final[final.index("</head>") :])
    )
    assert not re.search(r"[\ue000-\ue2ff]", final + drawn)


@pytest.mark.parametrize("company", STUDIOS)
def test_the_review_and_the_files_draw_the_same_slides(company: str | None) -> None:
    pages = [
        _painter(deck).final_page(deck.current.slides, "pt")
        for deck in (_deck(company), _deck(company, finished=False))
    ]
    text = [re.findall(r">([^<>]+)<", page[page.index("<body") :]) for page in pages]
    assert text[0] == text[1]


# Scenario: Typing changes the slide
@pytest.mark.parametrize("company", STUDIOS)
def test_every_kind_of_text_is_marked(company: str | None) -> None:
    deck = _deck(company)
    page = _painter(deck).drawing(deck.current.slides, "pt", _FILES).page
    found = set(_EDITED.findall(page))
    lists = {"summary_points[2].body"}
    if company is None:
        lists |= {"features[0].title", "actions[2].body"}
    assert found >= {"heading", "body", *lists}


# Scenario: The size of a text
@pytest.mark.parametrize("company", STUDIOS)
@pytest.mark.parametrize("step", [-2, 1])
def test_the_files_and_the_drawing_have_the_same_size(
    company: str | None, step: int
) -> None:
    deck = _deck(company)
    slides, painter = _sized(deck, "body", step), _painter(deck)
    own = painter.final_page(deck.current.slides, "pt")
    final = painter.final_page(slides, "pt")
    drawn = painter.drawing(slides, "pt", _FILES).page
    assert final != own
    assert painter.final_page(slides, "en") == painter.final_page(
        deck.current.slides, "en"
    )
    sizes = [_sizes(page) for page in (final, drawn)]
    assert sizes[0] == sizes[1]
    assert sizes[0] != _sizes(own)


def _sizes(page: str) -> list[str]:
    return re.findall(r"font-size:\s*[\d.]+(?:px|em)", page[page.index("<body") :])


# Scenario: The size of a text
@pytest.mark.parametrize("company", STUDIOS)
def test_a_size_is_stored_with_the_slide_and_leaves_it_again(
    company: str | None,
) -> None:
    deck = _deck(company)
    row = deck.source.rows[2]
    (record,) = [
        each
        for each in deck.records_of(_sized(deck, "body", 2))
        if each["slide_index"] == 3
    ]
    written = slide_with_copy(row, record)
    assert (written.extras or {})["text_sizes"] == {"pt": {"body": 2}}
    assert _hashed_extras(written) != _hashed_extras(row)
    assert "text_sizes" not in _hashed_extras(row)

    stored = localized_from_slides([written])
    assert stored[0]["text_sizes"] == {"pt": {"body": 2}}
    kept = merge_localized_slide_edits(stored, [{"slide_index": 3}])
    assert kept[0]["text_sizes"] == {"pt": {"body": 2}}
    back = merge_localized_slide_edits(stored, [{"slide_index": 3, "text_sizes": {}}])
    assert slide_with_copy(written, back[0]) == row


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        (None, None),
        ({"pt": {"heading": 0}}, None),
        ({"pt": ["heading"], "fr": {"heading": 1}}, None),
        ({"pt": {"heading": 9, "body": -9}}, {"pt": {"heading": 3, "body": -3}}),
        (
            {"en": {"features[1].title": 1, "a b": 1, "x[1]": 1, "body": True}},
            {"en": {"features[1].title": 1}},
        ),
    ],
)
def test_only_known_steps_are_kept(raw: object, clean: object) -> None:
    assert clean_text_sizes(raw) == clean


def test_a_step_is_a_fixed_ratio() -> None:
    assert size_factor(0) == 1
    assert size_factor(-1) * size_factor(1) == pytest.approx(1)


def test_a_font_is_found_by_its_name_only() -> None:
    assert font_file("caveat-latin-700.woff2").suffix == ".woff2"
