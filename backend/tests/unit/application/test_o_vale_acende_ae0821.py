"""What only the valley promises: one picture, more light, exact colours.

Gherkin: tests/features/o_vale_acende_ae0821.feature
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import pairwise
from typing import cast

import pytest

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import (
    SlideData,
    slides_data_for_language,
    subject_of,
)
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families.brand import brand_from
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.application.services.carousel_template.readable_color import (
    contrast_of,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_O_VALE_ACENDE
from rag_backend.domain.slide_fonts import font_address
from tests.support.family_deck import (
    CHOSEN_NAME,
    DeckCase,
    draw_family,
    family_deck,
    family_project,
)

_FAMILY = TEMPLATE_O_VALE_ACENDE
_HILL = re.compile(r'<path class="(?:deep|night)" d="M0 (\d+)C([^"]*?)V1350H0Z"/>')
_PIECE = re.compile(r'data-piece="([^"]+)"')
_NAME = re.compile(r'data-composition="([\w-]+)"')
_SKY = re.compile(r'<path class="(\w+)" d="M0 0H1080V1350H0Z"/>')
_LONG = "Uma frase comprida que conta tudo com calma e sem cortar nada. " * 14


def _slides(count: int, body: str = "Um texto curto sobre isso.") -> list[SlideData]:
    middle = [
        SlideData(number, "content", f"Pergunta {number}", body)
        for number in range(2, count)
    ]
    return [
        SlideData(1, "intro", "Três perguntas difíceis", "E uma resposta."),
        *middle,
        SlideData(count, "cta", "", "", closing_line="Qual é a sua?"),
    ]


def _drawn(slides: list[SlideData], language: str = "pt") -> list[str]:
    project = replace(
        family_project(_FAMILY), slide_count=len(slides), language=language
    )
    page = run_design(
        project, slides, template=CarouselTemplateBuilder(), language=language
    )
    return page.split('<div class="ig-post">')[1:]


# Scenario: One valley goes through all slides
@pytest.mark.parametrize("count", [5, 7, 10])
def test_the_hills_go_on_over_every_edge(count: int) -> None:
    slides = _drawn(_slides(count))
    hills = [_HILL.findall(slide) for slide in slides]
    assert all(len(each) >= 3 for each in hills[:-1])
    for one, two in pairwise(hills[:-1]):
        ends = [int(path.split()[-1]) for _, path in one]
        assert ends == [int(start) for start, _ in two]


# Scenario: One valley goes through all slides
@pytest.mark.parametrize("count", [5, 7, 10])
def test_the_day_goes_from_dusk_to_dawn(count: int) -> None:
    skies = [_SKY.findall(slide)[0] for slide in _drawn(_slides(count))]
    assert skies[0] == skies[-1] == "sun"
    assert set(skies[1:-1]) == {"night", "deep"}


# Scenario: More windows are lit on every slide
def test_the_valley_lights_up() -> None:
    slides = _drawn(_slides(8))
    lit = [slide.count('class="lit glass') for slide in slides]
    dark = [slide.count('class="glass') for slide in slides]
    assert lit[0] == 0
    assert dark[-1] == 0
    shares = [on / (on + off) for on, off in zip(lit, dark, strict=True) if on + off]
    assert shares[0] < shares[len(shares) // 2] < shares[-1]


# Scenario: The company's own colours light the valley
@pytest.mark.parametrize(
    "colors",
    [("#4a1942", "#ff9f1c"), ("#0f766e", "#ff7f6b"), ("#14161a", "#8a8d91")],
)
def test_the_colors_are_the_companys_own(colors: tuple[str, str]) -> None:
    given = set(FAMILIES[_FAMILY].tones(brand_from(colors)).values())
    assert set(colors) <= given


# Scenario: A loud colour that hides the houses gives way
def test_walls_and_roofs_are_seen_against_any_sky() -> None:
    for colors in (("#10244f", "#fff7f0"), ("#ffffff",), ("#000000",)):
        tones = FAMILIES[_FAMILY].tones(brand_from(colors))
        assert contrast_of(tones["--sun"], tones["--paper"]) >= 1.3
        assert contrast_of(tones["--sun"], tones["--night"]) >= 2.4
        assert contrast_of(tones["--deep"], tones["--night"]) >= 1.2
        assert contrast_of(tones["--on-sun"], tones["--sun"]) >= 4.5


# Scenario: Both languages show the same drawing
def test_both_languages_show_the_same_drawing() -> None:
    texts = ["Chuva forte na rua", "O pão e o forno", "O médico pede exame", "O fim"]
    english = ["Nothing", "Something", "Everything", "The end"]
    slides = [
        SlideData(
            number,
            "intro" if number == 1 else "content",
            text,
            "",
            translation_en={"heading": english[number - 1]},
        )
        for number, text in enumerate(texts, 1)
    ]
    swapped = slides_data_for_language(slides, "en")
    assert [each.heading for each in swapped] == english
    assert [subject_of(each) for each in swapped] == texts
    pieces = [
        [_PIECE.findall(slide) for slide in _drawn(each, language)]
        for each, language in ((slides, "pt"), (swapped, "en"))
    ]
    assert pieces[0] == pieces[1]
    assert any(pieces[0])


# Scenario: Both languages show the same drawing
def test_a_window_shows_the_same_in_both_languages() -> None:
    points = [{"title": "Um café", "body": ""}, {"title": "O contrato", "body": ""}]
    others = [{"title": "One", "body": ""}, {"title": "Two", "body": ""}]
    listed = SlideData(
        2,
        "summary",
        "Dois pontos",
        "",
        summary_points=points,
        translation_en={"heading": "Two points", "summary_points": others},
    )
    slides = [*_slides(3)[:1], listed, *_slides(3)[2:]]
    own = _PIECE.findall(_drawn(slides)[1])
    english = _PIECE.findall(_drawn(slides_data_for_language(slides, "en"), "en")[1])
    assert own == english
    assert own[0] == "sills/cup"


# Scenario: The words choose the drawing
def test_the_subject_is_every_text_of_a_slide() -> None:
    slide = SlideData(
        1,
        "content",
        "Título",
        "Texto",
        summary_points=[{"title": "Ponto", "body": "Corpo"}],
        stats=[{"value": "3x", "label": "mais"}],
        insight={"quote": "Dito", "name": "Alguém"},
    )
    assert subject_of(slide) == "Título Texto\nPonto Corpo\n3x mais\nDito"


# Scenario: No picture is generated for a family that draws every slide
def test_no_picture_is_generated() -> None:
    assert artwork_slide_numbers(family_project(_FAMILY)) == frozenset()


# Scenario: No picture is generated for a family that draws every slide
def test_a_chosen_photo_is_shown_in_the_valley() -> None:
    look = {"backdrop": {"source": "picture", "picture": CHOSEN_NAME}}
    page = draw_family(_FAMILY, replace(DeckCase(), look=look))
    slides = page.split('<div class="ig-post">')[1:]
    assert all('class="slide-artwork"' in slide for slide in slides[:-1])
    names = set(_NAME.findall(page))
    assert {"placa", "placa-na-rua", "janela"} <= names


# Scenario: Long texts leave the drawing instead of covering it
def test_a_very_long_text_gets_a_plain_wall() -> None:
    slides = _slides(5, _LONG)
    names = [_NAME.findall(slide)[0] for slide in _drawn(slides)]
    assert names[1:-1] == ["parede"] * 3
    usual = [_NAME.findall(slide)[0] for slide in _drawn(_slides(5))]
    assert len(set(usual[1:-1])) == 3


# Scenario: It rains only when the text is about weather
def test_a_flash_has_its_own_slide() -> None:
    slides = _slides(5)
    slides[2] = replace(slides[2], heading="Queda de raio na rua")
    slides[3] = replace(slides[3], heading="A rua ficou com alagamento")
    drawn = _drawn(slides)
    assert _NAME.findall(drawn[2]) == ["raio"]
    assert 'data-piece="street/boat"' in drawn[3]


# Scenario: The fonts are asked for as they are offered
def test_the_fonts_are_asked_for_as_they_are_offered() -> None:
    fraunces = font_address("Fraunces")
    assert "ital,opsz,wght@0,9..144,100..900;1,9..144,100..900" in fraunces
    assert "ital,wght@0,400;0,700;1,400;1,700" in font_address("Atkinson Hyperlegible")
    assert "ital,wght@0,400..700;1,400..700" in font_address("Cabin")


# Scenario: Every point has its own window
def test_every_point_has_its_window() -> None:
    page = family_deck(DeckCase())
    count = len(page[1].summary_points or [])
    sills = [each for each in _PIECE.findall(_drawn(page)[1]) if "sills/" in each]
    assert len(set(sills)) == count == 4


# Scenario: Every slide says whose it is
@pytest.mark.parametrize("handle", ["pessoa.exemplo", "a.conta.mais.comprida.ate.hoje"])
def test_every_slide_names_the_account(handle: str) -> None:
    project = replace(family_project(_FAMILY), slide_count=5, creator_handle=handle)
    page = run_design(project, _slides(5), template=CarouselTemplateBuilder())
    slides = page.split('<div class="ig-post">')[1:]
    assert all(f"@{handle}<" in slide for slide in slides)


# Scenario: The words choose the drawing
def test_an_old_item_that_is_a_plain_text_is_read() -> None:
    stored = cast(list[dict[str, str]], ["Um ponto"])
    slide = SlideData(1, "closing", "Título", "", features=stored)
    assert subject_of(slide) == "Título\nUm ponto"
