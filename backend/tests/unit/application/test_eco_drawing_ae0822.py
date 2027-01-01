"""The hill line, the letters on it and the colours of the echo design.

Gherkin: tests/features/eco_design_ae0822.feature
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import pairwise

import pytest

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel_template.families.brand import brand_of
from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    Point,
    Quote,
    SlideKind,
)
from rag_backend.application.services.carousel_template.families.eco import ECO
from rag_backend.application.services.carousel_template.families.eco.echoes import (
    Fading,
    Slope,
    Valley,
    falling,
    largest_run,
    running,
)
from rag_backend.application.services.carousel_template.families.eco.ridge import (
    Gap,
    Node,
    Ridge,
    deepest,
    level_ridge,
    shallowest,
)
from rag_backend.application.services.carousel_template.families.eco.standing import (
    Stand,
    standing,
)
from rag_backend.modules.business_profile import new_studio_key
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.company_families import company_project
from tests.support.family_deck import (
    CHOSEN_NAME,
    DeckCase,
    draw_family,
    family_project,
)
from tests.support.served_companies import serve_companies
from tests.support.studio_company import ANSWERS

_ECO = "eco"
_POINTS = (Point("Um", "dois"), Point("Três", "quatro"), Point("Cinco", "seis"))
_KINDS = {
    SlideKind.TEXT: FamilySlide(SlideKind.TEXT, heading="O forno", body="O forno."),
    SlideKind.POINTS: FamilySlide(SlideKind.POINTS, heading="Lista", points=_POINTS),
    SlideKind.NUMBERS: FamilySlide(SlideKind.NUMBERS, heading="Conta", points=_POINTS),
    SlideKind.QUOTE: FamilySlide(SlideKind.QUOTE, quote=Quote("Eu disse", "Ana")),
}
_GROUND = re.compile(
    r'class="(?:ground|night)" d="M0 ([\d.]+)C([\d.]+) ([\d.]+) .*?'
    r"([\d.]+) ([\d.]+) 1080 ([\d.]+)V"
)


def _edges(drawn: DrawnSlide) -> tuple[tuple[float, float], tuple[float, float]]:
    """How low the line is at both edges, and how far it falls there per pixel."""
    found = _GROUND.search(drawn.markup)
    assert found is not None
    start, left, top, right, low, end = map(float, found.groups())
    return (start, (top - start) / left), (end, (end - low) / (1080 - right))


def _deck(total: int) -> list[DrawnSlide]:
    middle = [_KINDS[kind] for kind in (*_KINDS, *_KINDS)][: total - 2]
    slides = [
        FamilySlide(SlideKind.COVER, heading="Capa", body="Texto"),
        *middle,
        FamilySlide(SlideKind.CLOSING, heading="E aí?"),
    ]
    return [
        ECO.draw(replace(each, number=at, total=total, turn=at // 5))
        for at, each in enumerate(slides, start=1)
    ]


# Scenario: One line runs through the whole carousel
@pytest.mark.parametrize("total", range(5, 11))
def test_the_line_goes_on_in_the_next_slide(total: int) -> None:
    edges = [_edges(each) for each in _deck(total)]
    assert len(edges) == total
    for (_, leaves), (enters, _) in pairwise(edges):
        assert leaves[0] == pytest.approx(enters[0], abs=0.2)
        assert leaves[1] == pytest.approx(enters[1], abs=0.02)


# Scenario: One line runs through the whole carousel
def test_a_line_between_texts_keeps_to_its_gap() -> None:
    for number in range(1, 11):
        high, low = deepest(number) + 60, deepest(number) + 160
        line = level_ridge(number, Gap(high, low))
        assert line.highest(80, 1000) >= high
        assert line.lowest(80, 1000) <= low
        passing = Gap(shallowest(number) - 10, deepest(number) + 10, middle=600)
        assert len(level_ridge(number, passing).nodes) == 3


# Scenario: One line runs through the whole carousel
def test_a_line_knows_its_parts() -> None:
    line = Ridge((Node(0, 100), Node(540, 400), Node(1080, 100)))
    assert (line.top(-5), line.top(540), line.top(2000)) == (100, 400, 100)
    assert (line.highest(), line.lowest()) == (100, 400)
    assert line.lowered(50).lowest() == 450
    assert line.pieces(0, 1000).count("M") == 1
    assert line.pieces(0, 300).count("M") == 2
    assert line.pieces(500, 900) == ""
    assert line.cut(100).startswith("polygon(0px 0px,")


def _level(top: float) -> Ridge:
    return Ridge((Node(0, top), Node(1080, top)))


# Scenario: The statement in narrow letters
def test_a_short_word_is_said_again_and_paler() -> None:
    stand = Stand(_level(700), 70, 1010, 300)
    short, long = standing("oi", stand), standing("qualquer pessoa", stand)
    assert short.count("<g") > 1
    assert 'opacity="0.5"' in short
    assert long.count("<g") == 1
    assert long.count("<text") == len("qualquerpessoa")
    assert ">Q</text>" in long


# Scenario: The word that echoes
def test_an_echo_gets_smaller_until_nobody_reads_it() -> None:
    slope = Slope(_level(500), 0, 1080)
    drawn = running("eco", slope, Fading(120, 0.5, 6, "way"))
    sizes = [int(each) for each in re.findall(r'font-size="(\d+)"', drawn)]
    assert sizes == [120, 60]
    assert re.findall(r'path id="([\w-]+)"', drawn) == ["way-0", "way-1"]
    assert running("eco" * 20, slope, Fading(120, 0.9, 2, "way")) == ""


# Scenario: The word that echoes
def test_a_word_in_a_valley_gets_narrower() -> None:
    line = Ridge((Node(0, 500), Node(540, 1000, 1.5, -1.5), Node(1080, 500)))
    drawn = falling("forno", Valley(line, 540, 300))
    sizes = [int(each) for each in re.findall(r'font-size="(\d+)"', drawn)]
    assert sizes == sorted(sizes, reverse=True)
    assert 3 <= len(sizes) <= 6
    assert min(sizes) >= 34
    slope = Slope(line, 40, 540)
    assert largest_run("forno", slope, 1000) > largest_run("beneficiário", slope, 1000)


# Scenario: A rule that is over is struck out
def test_the_rule_is_struck_out_whatever_its_turn() -> None:
    body = "A resolução revogou a portaria 88 de 2009."
    slide = FamilySlide(SlideKind.TEXT, heading="Mudou", body=body, number=2)
    for turn in range(3):
        drawn = ECO.draw(replace(slide, turn=turn))
        assert drawn.composition == "riscado"
        assert drawn.markup.count('class="strike"') == 1
        assert drawn.fits
    plain = ECO.draw(replace(slide, body="A portaria 88 de 2009 vale."))
    assert "strike" not in plain.markup


# Scenario: Nothing echoes that would say something else alone
def test_a_slide_without_a_word_has_no_letters_but_its_texts() -> None:
    body = "A massa cresce."
    for turn in range(3):
        slide = FamilySlide(SlideKind.TEXT, heading="O forno não apaga", body=body)
        drawn = ECO.draw(replace(slide, number=turn + 2, turn=turn))
        assert "<text" not in drawn.markup
        assert drawn.fits


# Scenario: The same carousel is always drawn the same
@pytest.mark.parametrize("language", ["pt", "en"])
def test_two_drawings_are_the_same(language: str) -> None:
    case = DeckCase(language, real=True)
    assert draw_family(_ECO, case) == draw_family(_ECO, case)


# Scenario: The colours a company gave
@pytest.mark.parametrize(
    ("main", "accent"), [("#4a1942", "#ff9f1c"), ("#14171c", "#9aa0a6")]
)
def test_the_companys_two_colors_stay_as_they_are(
    main: str, accent: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = new_studio_key()
    serve_companies(monkeypatch, key)
    colors = {"main": main, "accent": accent}
    answers = StudioAnswers.model_validate({**ANSWERS, "colors": colors})
    own = brand_of(company_project(_ECO, studio_profile(key, answers)))
    assert own is not None
    tones = ECO.tones(own)
    assert (tones["--hill"], tones["--sky"]) == (main, accent)
    assert tones["--night"] != main


# Scenario: One line runs through the whole carousel
def test_a_real_deck_names_every_composition() -> None:
    page = draw_family(_ECO, DeckCase(real=True))
    names = re.findall(r'data-composition="([\w-]+)"', page.split("</style>", 1)[1])
    assert names[0] == "chamado"
    assert names[-1] == "volta"
    assert {"camadas", "degraus", "medidas", "voz"} <= set(names)


# Scenario: No picture is generated for a design of pure lettering
def test_no_picture_is_generated_in_the_personal_studio() -> None:
    assert artwork_slide_numbers(family_project(_ECO)) == frozenset()


# Scenario: No picture is generated for a design of pure lettering
def test_a_chosen_photo_is_still_shown() -> None:
    look = {"backdrop": {"source": "picture", "picture": CHOSEN_NAME}}
    page = draw_family(_ECO, replace(DeckCase(), look=look))
    slides = page.split('<div class="ig-post">')[1:]
    assert all('class="slide-artwork"' in slide for slide in slides[:-1])
