"""What only the street promises: one picture, a closed and an open shop, no own words.

Gherkin: tests/features/a_rua_abre_ae0823.feature
"""

from __future__ import annotations

import html
import re
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import pytest

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import (
    SlideData,
    slides_data_for_language,
)
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families.a_rua_abre import wares
from rag_backend.application.services.carousel_template.families.a_rua_abre.closing import (
    draw_closing,
)
from rag_backend.application.services.carousel_template.families.a_rua_abre.scene import (
    small_things,
)
from rag_backend.application.services.carousel_template.families.a_rua_abre.street import (
    house_of,
)
from rag_backend.application.services.carousel_template.families.a_rua_abre.trades import (
    QUIET,
    WARE_WORDS,
    WORLD_WARES,
    ware_of,
)
from rag_backend.application.services.carousel_template.families.a_rua_abre.wares import (
    Spot,
    Ware,
    drawn,
    stand,
)
from rag_backend.application.services.carousel_template.families.brand import brand_from
from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
    SlideKind,
)
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Sill,
)
from rag_backend.application.services.carousel_template.families.scenery.subject_words import (
    World,
)
from rag_backend.application.services.carousel_template.readable_color import (
    contrast_of,
)
from rag_backend.domain.constants.visual_templates import TEMPLATE_A_RUA_ABRE
from tests.support.family_deck import (
    CHOSEN_NAME,
    DeckCase,
    draw_family,
    family_project,
)

_FAMILY = TEMPLATE_A_RUA_ABRE
_WARE = re.compile(r'data-ware="(\w+)"')
_NAME = re.compile(r'data-composition="([\w-]+)"')
_LONG = "Uma frase comprida que conta tudo com calma e sem cortar nada. " * 10
_FILES = Path(wares.__file__).parent / "wares"
_INKS = (
    ("--on_sun", "--plate"),
    ("--on_plate", "--plate"),
    ("--on_pale", "--pale"),
    ("--on_paper", "--paper"),
    ("--paper", "--deep"),
    ("--paper", "--night"),
    ("--glow", "--deep"),
)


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


def _street(*texts: str) -> list[Ware]:
    return [ware_of(texts, (at, len(texts))) for at in range(1, len(texts) + 1)]


def _words(slide: str) -> set[str]:
    """Every word a person sees on the slide."""
    body = re.sub(r"<(style|script)\b.*?</\1>", " ", slide, flags=re.DOTALL)
    return set(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())


# Scenario: One street goes through all slides
@pytest.mark.parametrize("total", [1, 2, 5, 7, 10, 13])
def test_neighbours_are_painted_unlike_each_other(total: int) -> None:
    houses = [house_of(number, total) for number in range(1, total + 1)]
    for one, two in pairwise(houses):
        assert (one.wall, one.sign) != (two.wall, two.sign)
        assert one.wall != two.wall


# Scenario: The street starts closed and ends open
@pytest.mark.parametrize(
    ("language", "closed", "opened"),
    [("pt", "FECHADO", "ABERTO"), ("en", "CLOSED", "OPEN")],
)
def test_the_street_opens(language: str, closed: str, opened: str) -> None:
    slides = _drawn(_slides(6), language)
    assert [closed in _words(slide) for slide in slides] == [True] + [False] * 5
    assert [opened in _words(slide) for slide in slides] == [False] * 5 + [True]
    assert _WARE.findall(slides[0]) == _WARE.findall(slides[-1])


# Scenario: The street starts closed and ends open
def test_the_street_has_no_other_words_of_its_own() -> None:
    slides = _slides(6)
    project = family_project(_FAMILY)
    given = " ".join(
        text
        for slide in slides
        for text in (slide.heading, slide.body, slide.closing_line or "")
    )
    own: set[str] = set().union(*map(_words, _drawn(slides))) - set(given.split())
    signed = {f"@{project.creator_handle}", *str(project.creator_name).split()}
    left = own - signed - {"FECHADO", "ABERTO"}
    assert all("." in each for each in left), left


# Scenario: The company's own colours paint the street
@pytest.mark.parametrize(
    "colors",
    [("#4a1942", "#ff9f1c"), ("#0f766e", "#ff7f6b"), ("#14161a", "#8a8d91")],
)
def test_the_colors_are_the_companys_own(colors: tuple[str, str]) -> None:
    given = FAMILIES[_FAMILY].tones(brand_from(colors))
    assert given["--deep"] == colors[0]
    assert given["--sun"] == colors[1]


# Scenario: The company's own colours paint the street
@pytest.mark.parametrize(
    "colors",
    [
        ("#4a1942", "#ff9f1c"),
        ("#10244f", "#fff7f0"),
        ("#ffffff",),
        ("#000000",),
        ("#777777", "#808080"),
        ("#ffe600", "#fff200"),
        ("#0000ff", "#ff0000"),
    ],
)
def test_every_ink_is_read_on_its_ground(colors: tuple[str, ...]) -> None:
    tones = FAMILIES[_FAMILY].tones(brand_from(colors))
    for ink, ground in _INKS:
        assert contrast_of(tones[ink], tones[ground]) >= 4.5, (ink, ground)
    assert contrast_of(tones["--sun"], tones["--paper"]) >= 1.25
    assert contrast_of(tones["--sun"], tones["--night"]) >= 2.4


# Scenario: The words choose the shops
@pytest.mark.parametrize(
    ("cover", "ware"),
    [
        ("Remédio para dor: quando ir ao médico", Ware.PHARMACY),
        ("Assinou o contrato? A lei protege", Ware.TYPEWRITER),
        ("Um software que escreve código", Ware.COMPUTER),
        ("Por que o pão fica duro", Ware.BREAD),
        ("A IA e o algoritmo", Ware.COMPUTER),
    ],
)
def test_the_first_shop_is_of_the_subject(cover: str, ware: Ware) -> None:
    texts = (cover, "Um texto", "Outro texto", "O fim")
    assert _street(*texts)[0] == ware
    assert _street(*texts) == _street(*texts)


# Scenario: A subject without a shop gets quiet things
@pytest.mark.parametrize("total", [5, 10, 13])
def test_no_subject_gives_quiet_things(total: int) -> None:
    street = _street(*["Uma frase"] * total)
    once = min(total - 1, len(QUIET))
    assert street[:once] == list(QUIET[:once])
    assert set(street) <= set(QUIET)
    assert street[-1] == street[0]


# Scenario: A subject without a shop gets quiet things
def test_a_street_without_texts_has_shops_too() -> None:
    assert ware_of((), (1, 1)) == QUIET[0]
    assert ware_of(("Uma frase",), (3, 5)) == QUIET[2]


# Scenario: A slide that names nothing shows what the carousel is about
def test_a_slide_without_a_word_takes_the_subject_of_the_others() -> None:
    texts = ("Quem paga as contas?", "O INSS avalia", "Leia a apólice", "Tudo", "Fim")
    office = {Ware.PAPERS, Ware.TYPEWRITER, Ware.DESK_LAMP, Ware.ARMCHAIR, Ware.BOOKS}
    assert set(_street(*texts)) <= office


# Scenario: Food and drink need a word for them
@pytest.mark.parametrize("world", [each for each in World if each != World.FOOD])
def test_no_other_subject_offers_food(world: World) -> None:
    food = {Ware.POT, Ware.BREAD, Ware.COFFEE}
    assert not food & {*WORLD_WARES[world], *QUIET}
    assert not {Sill.PAN, Sill.CUP} & set(small_things(["quando a água sobe"], 4))
    assert Sill.CUP in small_things(["um café"], 2)


# Scenario: The words choose the shops
def test_a_named_thing_is_kept_for_the_slide_that_names_it() -> None:
    street = _street("O imposto e o banco", "Tudo", "Abra a loja", "Mais", "O fim")
    assert street[2] == Ware.REGISTER
    assert street.count(Ware.REGISTER) == 1
    again = _street("Assinou o contrato?", "A cláusula", "O contrato", "O fim")
    assert again[:3].count(Ware.TYPEWRITER) == 1


# Scenario: Both languages show the same street
def test_both_languages_show_the_same_street() -> None:
    texts = ["Remédio e consulta", "O pão e o forno", "O contrato e a lei", "O fim"]
    slides = [
        SlideData(
            number,
            "intro" if number == 1 else "content",
            text,
            "",
            translation_en={"heading": "Something else"},
        )
        for number, text in enumerate(texts, 1)
    ]
    english = slides_data_for_language(slides, "en")
    assert [each.heading for each in english] == ["Something else"] * 4
    own, other = (
        [_WARE.findall(slide) for slide in _drawn(each, language)]
        for each, language in ((slides, "pt"), (english, "en"))
    )
    assert own == other
    assert own[0] == [Ware.PHARMACY.value]


# Scenario: Every thing of the shops can be drawn
@pytest.mark.parametrize("ware", Ware)
def test_every_ware_is_a_drawing_without_words_or_colors(ware: Ware) -> None:
    found = drawn(ware)
    assert found.width >= 100
    assert found.height >= 100
    assert not re.search(r"<text|#[0-9a-f]{3}|url\(|fill=|stroke=", found.inner)
    spot = Spot(500, 1200, 300, 200)
    wide, tall = spot.size(ware)
    assert wide <= 300.01
    assert tall <= 200.01
    assert f'data-ware="{ware.value}"' in stand(ware, spot)


# Scenario: Every thing of the shops can be drawn
def test_no_file_and_no_ware_is_left_out() -> None:
    assert {each.stem for each in _FILES.glob("*.svg")} == {each.value for each in Ware}
    assert set(WORLD_WARES) == set(World)
    offered = {ware for street in WORLD_WARES.values() for ware in street}
    assert offered | set(QUIET) | set(WARE_WORDS) == set(Ware)


# Scenario: Every thing of the shops can be drawn
def test_a_file_that_is_no_drawing_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "wares").mkdir()
    (tmp_path / "wares" / "pot.svg").write_text("nothing", encoding="utf-8")
    monkeypatch.setattr(wares, "_HERE", tmp_path)
    with pytest.raises(ValueError, match="pot"):
        drawn.__wrapped__(Ware.POT)


# Scenario: Nothing in a window looks like an amount
def test_no_coins_and_no_person_stand_on_a_shelf() -> None:
    texts = ["dinheiro, moedas, poupança e a pessoa que paga", "money coins savings"]
    found = small_things(texts, 2)
    assert len(set(found)) == 2
    assert not {Sill.COINS, Sill.PERSON} & set(found)


# Scenario: Long texts take the place of the things
def test_a_very_long_text_fills_the_window() -> None:
    slides = _drawn(_slides(6, _LONG))
    assert [_NAME.findall(slide)[0] for slide in slides[1:-1]] == [
        "vitrine-escrita"
    ] * 4
    usual = [_NAME.findall(slide)[0] for slide in _drawn(_slides(6))[1:-1]]
    assert usual == ["prateleiras", "espelho", "quadro", "lampadas"]


# Scenario: A photo a person chose is in the window
def test_a_chosen_photo_is_in_the_window() -> None:
    assert artwork_slide_numbers(family_project(_FAMILY)) == frozenset()
    look = {"backdrop": {"source": "picture", "picture": CHOSEN_NAME}}
    page = draw_family(_FAMILY, replace(DeckCase(), look=look))
    slides = page.split('<div class="ig-post">')[1:]
    assert all('class="slide-artwork"' in slide for slide in slides[:-1])
    names = set(_NAME.findall(page))
    assert {"vitrine-com-foto", "foto-na-vitrine", "foto-e-quadro"} <= names


# Scenario: The last shop is there without a name and without a logo
def test_the_last_shop_without_a_name() -> None:
    slide = FamilySlide(SlideKind.CLOSING, heading="Até logo", number=5, total=5)
    found = draw_closing(slide)
    assert found.fits
    assert "Até logo" in found.markup
    assert 'class="sign name"' not in found.markup
    assert "closing-avatar" not in found.markup
