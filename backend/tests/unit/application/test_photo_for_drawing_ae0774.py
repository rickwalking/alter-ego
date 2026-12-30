"""A photo in the place of the drawing, as the page of a company's deck has it.

Gherkin: tests/features/photo_for_drawing_ae0774.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template.etiqueta import (
    drawn_labels,
    drawn_words,
)
from rag_backend.application.services.carousel_template.etiqueta.photo import (
    PHOTO_RULES,
    PrintedPhoto,
    photo_print,
    photo_style,
    shows_photo,
    slide_photo,
)
from rag_backend.domain.models.slide_look import look_of
from tests.support.etiqueta_deck import deck_page, etiqueta_project, reference_slides
from tests.support.insurance_deployment import serve_insurance

PICTURE = "a" * 32 + ".jpg"
FILE = f"images/chosen/{PICTURE}"
CREDIT = {
    "author": "Ana & Rui",
    "licence": "CC BY 4.0",
    "page": "https://commons.wikimedia.org/wiki/File:Casa.jpg",
}
_SLIDE = re.compile(
    r'<section class="slide[^>]*data-etiqueta-slide="(\d+)".*?</section>', re.DOTALL
)


@pytest.fixture(autouse=True)
def _insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


def _deck(number: int, **backdrop: object) -> list[SlideData]:
    slides = reference_slides()
    look = {"backdrop": {"picture": PICTURE, **backdrop}}
    slides[number - 1] = replace(slides[number - 1], look=look)
    return slides


def _drawn(page: str) -> dict[int, str]:
    return {int(found[1]): found[0] for found in _SLIDE.finditer(page)}


# Scenario: A photo takes the place of the drawing
@pytest.mark.parametrize("number", [1, 3, 4, 5, 6])
def test_only_that_slide_changes(number: int) -> None:
    before = _drawn(deck_page(reference_slides()))
    page = deck_page(_deck(number))
    after = _drawn(page)
    assert [n for n in before if before[n] != after[n]] == [number]
    slide = after[number]
    assert slide.count("data-art") == 1
    assert '<div class="print-photo" style="left:24px;top:24px;width:864px;' in slide
    assert f'<img src="{FILE}" alt=""/>' in slide
    assert 'class="art"' not in slide
    assert PHOTO_RULES in page


# Scenario: The drawing comes back
@pytest.mark.parametrize(
    "look", [None, {"backdrop": {"picture": PICTURE, "source": "flat"}}]
)
def test_a_deck_without_a_photo_is_as_it_was(look: dict[str, object] | None) -> None:
    slides = reference_slides()
    slides[2] = replace(slides[2], look=look)
    page = deck_page(slides)
    assert page == deck_page(reference_slides())
    assert "print" not in page


# Scenario: A photo takes the place of the drawing
def test_the_words_of_the_hidden_drawing_are_not_read() -> None:
    project = etiqueta_project()
    slides = [
        {
            "number": str(each.slide_number),
            "type": each.slide_type,
            "heading": each.heading,
            "body": each.body,
            "visual": each.visual,
            "look": each.look,
        }
        for each in _deck(3)
    ]
    assert drawn_labels(project, slides, "pt")[3] == ()
    assert drawn_labels(project, slides, "pt")[1] == ("Bia", "Rodrigo")
    assert "vó Lu" not in drawn_words(project, slides, "pt")[3].words


# Scenario: A photo of others names its author
@pytest.mark.parametrize(
    ("language", "words"),
    [
        ("pt", "Foto: Ana &amp; Rui · CC BY 4.0 (editada)"),
        ("en", "Photo: Ana &amp; Rui · CC BY 4.0 (edited)"),
    ],
)
def test_the_credit_is_on_the_print(language: str, words: str) -> None:
    slide = _drawn(deck_page(_deck(3, credit=CREDIT), language))[3]
    assert f'font-size="24" font-weight="500">{words}</text>' in slide


# Scenario: A very long name of an author
def test_a_long_credit_gets_smaller_and_then_narrower() -> None:
    small = photo_print(PrintedPhoto(FILE, "A" * 60), (84, 700))
    assert 'data-fit="864"' in small
    assert 'font-size="24"' not in small
    narrow = photo_print(PrintedPhoto(FILE, "A" * 90), (84, 700))
    assert 'textLength="864" lengthAdjust="spacingAndGlyphs"' in narrow
    assert 'font-size="16"' in narrow
    assert "data-fit" not in narrow


def test_the_print_fills_the_room_and_leaves_an_edge() -> None:
    plain = photo_print(PrintedPhoto(FILE, turn=1.2), (84, 700))
    assert "left:84px;top:84px;width:912px;height:616px;rotate:1.2deg" in plain
    assert "width:864px;height:568px" in plain
    assert "<text" not in plain
    credited = photo_print(PrintedPhoto(FILE, "Ana"), (84, 700))
    assert "width:864px;height:534px" in credited
    assert 'x="24" y="595"' in credited
    assert "height:240px" in photo_print(PrintedPhoto(FILE), (84, 100))


# Scenario: The photo is placed and filtered
def test_its_place_and_filter_are_drawn() -> None:
    look = look_of({
        "backdrop": {"picture": PICTURE, "zoom": 150, "focus_x": 10, "saturation": 0}
    })
    assert photo_style(".x", look) == (
        "<style>\n  .x .print-photo img { object-position: 10% 25% !important; "
        "transform-origin: 10% 25%; transform: scale(1.5); "
        "filter: saturate(0%) !important; }\n</style>"
    )
    dots = look_of({"backdrop": {"picture": PICTURE, "effect": "dots"}})
    assert ".x .print-photo::before {" in photo_style(".x", dots)


def test_there_is_no_style_without_a_photo() -> None:
    for raw in (
        None,
        {"backdrop": {"saturation": 0}},
        {"backdrop": {"picture": PICTURE}},
    ):
        assert photo_style(".x", look_of(raw)) == ""


def test_neighbours_turn_the_other_way() -> None:
    slide = {"look": {"backdrop": {"picture": PICTURE, "credit": CREDIT}}}
    odd, even = slide_photo(slide, 1, "pt"), slide_photo(slide, 2, "pt")
    assert odd == PrintedPhoto(FILE, "Foto: Ana & Rui · CC BY 4.0 (editada)", 1.2)
    assert even is not None
    assert even.turn == -1.4
    assert shows_photo(slide)
    assert not shows_photo({})
    assert slide_photo({}, 1, "pt") is None


# Scenario: A slide without a drawing has no place for a photo
@pytest.mark.parametrize("number", [2, 7, 8])
def test_a_list_and_the_last_slide_show_no_photo(number: int) -> None:
    slide = _drawn(deck_page(_deck(number)))[number]
    assert FILE not in slide
