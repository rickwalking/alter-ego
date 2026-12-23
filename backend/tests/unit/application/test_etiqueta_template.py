"""The ``etiqueta`` slides, drawn from slide data.

Gherkin: tests/features/etiqueta_template.feature
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import pairwise

import pytest
from structlog.testing import capture_logs

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template.etiqueta import library
from rag_backend.application.services.carousel_template.etiqueta.label import (
    LabelBox,
    LabelText,
    paper_label,
)
from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    BODY_FACE,
    HAND_FACE,
    HEADING_FACE,
    Box,
    TextStyle,
    fit_line,
    fit_text,
    line_count,
    text_width,
)
from rag_backend.domain.slide_objects import OBJECT_KEYS, SLIDE_OBJECTS
from rag_backend.modules.business_profile import carousel_profile
from tests.support.etiqueta_deck import (
    deck_page,
    etiqueta_project,
    page_for,
    reference_slides,
    visual,
)
from tests.support.insurance_deployment import serve_insurance

_SLIDE = re.compile(
    r'<section class="slide on-(\w+)" data-etiqueta-slide="(\d+)" '
    r'data-composition="(\w+)" data-object="(\w*)">(.*?)</section>',
    re.DOTALL,
)
_HAND = re.compile(
    r'<text class="hand" data-fit="(\d+)" x="[\d.-]+" y="[\d.-]+" '
    r'font-size="([\d.]+)" text-anchor="\w+">([^<]*)</text>'
)
_LONG_HEADING = "Quem recebe o seguro é a pessoa que está escrita na apólice hoje"
_LONG_BODY = ("A regra vale para quem está escrito na apólice, com exceções. " * 4)[
    :200
]


@pytest.fixture(autouse=True)
def _insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


def _slides(page: str) -> list[tuple[str, str, str, str, str]]:
    return _SLIDE.findall(page)


def _middle(**fields: object) -> list[SlideData]:
    """The reference deck with slide 3 changed."""
    slides = reference_slides()
    slides[2] = replace(slides[2], translation_en=None, **fields)
    return slides


# Scenario: Render the reference deck
def test_the_reference_deck_keeps_the_approved_compositions() -> None:
    drawn = [(g, c, o) for g, _, c, o, _ in _slides(deck_page(reference_slides()))]
    assert drawn == [
        ("goiaba", "object", "lunchbox"),
        ("louca", "tags", ""),
        ("ceu", "object", "mugs"),
        ("mata", "object", "torn_label"),
        ("louca", "object_below", "folder"),
        ("goiaba", "object", "envelope"),
        ("ceu", "checklist", ""),
        ("mata", "cta", ""),
    ]


# Scenario: Render the reference deck
@pytest.mark.parametrize(
    ("language", "counter", "disclaimer", "label", "heading"),
    [
        ("pt", "3 de 8", "Vale o que está na sua apólice", "vó Lu", "Você escolhe"),
        ("en", "3 of 8", "Your policy terms prevail", "gran Lu", "You choose who"),
    ],
)
def test_each_language_has_its_words(
    language: str, counter: str, disclaimer: str, label: str, heading: str
) -> None:
    slides = _slides(deck_page(reference_slides(), language))
    third, last = slides[2][4], slides[-1][4]
    assert counter in third
    assert "Lei 15.040/2024, arts. 113 e 114" in third
    assert label in third
    assert heading in third
    assert disclaimer in last
    assert "@segurosdevida.demo" in last
    assert 'src="images/seguros-de-vida-mark.svg"' in last


# Scenario: Render the reference deck
def test_a_slide_without_a_source_is_signed_by_the_company() -> None:
    first = _slides(deck_page(reference_slides()))[0][4]
    assert "<span>Seguros de Vida</span><span>1 de 8</span>" in first


# Scenario: Render the reference deck
def test_the_page_needs_no_network_and_holds_no_personal_brand() -> None:
    page = deck_page(reference_slides())
    assert "https://" not in page
    assert page.count("data:font/ttf;base64,") == 2
    assert not re.search(r"pedro|marins|neon", page, re.IGNORECASE)


# Scenario: Long name on a label
@pytest.mark.parametrize("item", SLIDE_OBJECTS, ids=lambda item: item.key)
def test_the_longest_label_fits_its_object(item: object) -> None:
    text = "Conceição Ângela Zã"[: item.max_chars]
    labels = tuple(text for _ in item.labels)
    drawn = library.draw_object(library.DrawnObject(item.key, labels), "pt")
    written = _HAND.findall(drawn)
    assert len(written) == len(item.labels)
    for room, size, words in written:
        assert words == text
        assert text_width(text, HAND_FACE, float(size)) <= float(room)
        assert float(size) >= 20


# Scenario: Unknown object
@pytest.mark.parametrize("choice", [None, visual("umbrella", ("Bia", "Bia"))])
def test_an_unknown_object_becomes_the_roles_own(choice: object) -> None:
    with capture_logs() as logs:
        slides = reference_slides()
        slides[5] = replace(slides[5], visual=choice)
        drawn = _slides(deck_page(slides))[5]
    assert drawn[3] == "envelope"
    warning = next(log for log in logs if log["event"] == "slide_object_unknown")
    assert (warning["slide_number"], warning["used"]) == (6, "envelope")
    assert warning["requested"] == (choice["object"] if choice else None)


# Scenario: Longest copy
def test_the_object_gives_its_space_to_long_copy() -> None:
    def scale(slides: list[SlideData]) -> float:
        inner = _slides(deck_page(slides))[2][4]
        return float(re.search(r"scale\(([\d.]+)\)", inner)[1])

    assert scale(_middle(heading="Avise", body="Curto.")) == 1
    assert 0.6 < scale(_middle(heading=_LONG_HEADING, body=_LONG_BODY)) < 0.9


# Scenario: Longest copy
def test_long_copy_is_set_smaller_until_it_fits() -> None:
    style = TextStyle(HEADING_FACE, 1.0, (100, 50))
    assert fit_text("Avise", style, Box(900, 100)).size == 100
    shrunk = fit_text("Avise a seguradora hoje mesmo", style, Box(900, 100))
    assert (shrunk.size, shrunk.height) == (50, 50)
    assert fit_text("palavra " * 40, style, Box(900, 100)).size == 50
    assert fit_text("Responsabilidade", style, Box(600, 500)).size == 50
    assert fit_text("  ", style, Box(900, 100)).height == 0


def test_text_is_measured_with_the_templates_fonts() -> None:
    assert text_width("nome", HEADING_FACE, 100) != text_width("nome", BODY_FACE, 100)
    assert line_count("um dois", BODY_FACE, (40, 1000)) == 1
    assert line_count("um dois", BODY_FACE, (40, 90)) == 2
    assert fit_line("", Box(100, 60)) == 60
    assert fit_line("Bia", Box(1000, 60)) == 60
    assert fit_line("Bia" * 9, Box(100, 60)) < 20


# Scenario: Neighboring slides differ
@pytest.mark.parametrize("key", sorted(OBJECT_KEYS))
def test_neighbors_differ_whatever_object_is_chosen(key: str) -> None:
    slides = reference_slides()
    for index in (2, 3, 4, 5):
        slides[index] = replace(slides[index], visual=visual(key))
    drawn = _slides(deck_page(slides))
    compositions = [slide[2] for slide in drawn]
    assert all(a[0] != b[0] for a, b in pairwise(drawn))
    assert not any(
        len(set(compositions[i : i + 3])) == 1 for i in range(len(compositions) - 2)
    )
    assert len(set(compositions)) >= 3


# Scenario: Text from the model is not markup
def test_model_text_is_escaped_everywhere() -> None:
    bad = "<b>x</b>"
    slides = _middle(
        heading=bad,
        body=bad,
        visual=visual("folder", (bad, bad), (bad, bad)),
        citation={"source_id": "S1", "label": bad},
    )
    inner = _slides(deck_page(slides))[2][4]
    assert "<b>" not in inner
    assert inner.count("&lt;b&gt;x&lt;/b&gt;") == 5


# Scenario: Label text over the limit
@pytest.mark.parametrize("choice", [None, visual("mugs", ("Bia", "Bia"))])
def test_points_without_their_own_labels_are_numbered(choice: object) -> None:
    slides = reference_slides()
    slides[1] = replace(slides[1], visual=choice)
    words = [found[2] for found in _HAND.findall(_slides(deck_page(slides))[1][4])]
    assert words == ["1", "2", "3"]


def test_a_crossed_out_text_gets_a_line_as_long_as_itself() -> None:
    def strike(text: str) -> str:
        label = LabelText(lines=("Bia",), struck=text)
        return re.search(
            r'class="strike" d="([^"]+)"', paper_label(label, LabelBox(0, 0, 640, 268))
        )[1]

    assert strike("Téo") != strike("Rodrigo")
    assert "strike" not in paper_label(LabelText(("Bia",)), LabelBox(0, 0, 640, 268))


# Scenario: No generated images
@pytest.mark.parametrize("mode", ["educational", "news_analysis"])
def test_no_image_is_generated_for_this_template(mode: str) -> None:
    assert artwork_slide_numbers(etiqueta_project(mode)) == frozenset()


def test_a_news_deck_is_drawn_too() -> None:
    slides = [
        SlideData(1, "intro", "O prazo mudou", "Veja o que conferir."),
        SlideData(2, "summary", "O que mudou", "A regra nova já vale."),
        *(SlideData(n, "content", f"Efeito {n}", "Confira.") for n in (3, 4, 5)),
        SlideData(6, "closing", "O que fazer", "Leia a apólice."),
        SlideData(7, "cta", "Mande", ""),
    ]
    drawn = _slides(deck_page(slides, mode="news_analysis"))
    assert len(drawn) == 7
    assert all(a[0] != b[0] for a, b in pairwise(drawn))


def _luminance(color: str) -> float:
    channels = [int(color[start : start + 2], 16) / 255 for start in (1, 3, 5)]
    red, green, blue = (
        value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


# Scenario: Contrast
@pytest.mark.parametrize(
    ("text", "ground"),
    [
        ("mata", "goiaba"),
        ("mata", "ceu"),
        ("mata", "louca"),
        ("mata", "etiqueta"),
        ("mata", "lapis"),
        ("louca", "mata"),
        ("louca", "mata_clara"),
        ("goiaba_texto", "etiqueta"),
    ],
)
def test_text_reads_on_every_surface_it_sits_on(text: str, ground: str) -> None:
    visual_part = carousel_profile(etiqueta_project()).visual
    colors = {**visual_part.palette, **visual_part.shades}
    dark, light = sorted((_luminance(colors[text]), _luminance(colors[ground])))
    assert (light + 0.05) / (dark + 0.05) >= 4.5


# Scenario: The last slide names nobody
@pytest.mark.parametrize(
    ("language", "goal", "expected"),
    [
        ("pt", "send", ["quem precisa", "ver isto"]),
        ("en", "send", ["who needs", "to see this"]),
        ("pt", "follow", ["Seguros de Vida"]),
    ],
)
def test_the_last_label_has_a_default(
    language: str, goal: str, expected: list[str]
) -> None:
    slides = reference_slides()
    slides[7] = replace(slides[7], visual=None)
    page = page_for(etiqueta_project(goal=goal), slides, language)
    words = [found[2] for found in _HAND.findall(_slides(page)[7][4])]
    assert words == expected


# Scenario: A number keeps its hyphenated word
@pytest.mark.parametrize(
    ("heading", "whole"),
    [
        ("Does the 30-day period start?", ["30-day"]),
        ("**30-day** and 1-to-3 rules", ["30-day", "1-to-3"]),
        ("O prazo de 30 dias - e agora?", []),
        ("Bem-estar & seguro", []),
    ],
)
def test_a_number_keeps_its_hyphenated_word(heading: str, whole: list[str]) -> None:
    title = _slides(deck_page(_middle(heading=heading)))[2][4]
    assert re.findall(r'<span class="whole">([^<]*)</span>', title) == whole
