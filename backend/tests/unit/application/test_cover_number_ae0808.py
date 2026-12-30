"""A cover never promises another number of items than the carousel shows.

Gherkin: tests/features/cover_number_ae0808.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.application.services.carousel.announced_count import (
    false_announcements,
    settle_announcements,
    with_true_announcements,
)
from rag_backend.application.services.carousel.content_gate_repair_flow import (
    GateRepairContext,
    repair_blocked_content_gate,
)
from rag_backend.application.services.carousel.owner_autofix_plan import (
    AutofixContext,
    plan_autofix,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_review_pipeline import (
    validate_localized_slides,
)
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    FakeRepairer,
)

pytestmark = pytest.mark.unit

_CODE = "announced_count_false"
Slide = dict[str, object]


def _points(count: int, body: str = "Mexa com calma.") -> list[Slide]:
    return [
        {"icon_name": "target", "title": f"Ponto {letter}", "body": body}
        for letter in "abcdef"[:count]
    ]


def _list(kind: str, count: int, heading: str = "O plano") -> Slide:
    name = "summary_points" if kind == "summary" else "actions"
    body = "Guarde com calma."
    return {"slide_type": kind, "heading": heading, "body": body, name: _points(count)}


def _content(count: int, heading: str = "Olhe o forno") -> list[Slide]:
    return [
        {"slide_type": "content", "heading": heading, "body": "Fica mais leve."}
        for _ in range(count)
    ]


def _deck(
    cover: str, middle: list[Slide], last: str = "Salve e revise."
) -> list[Slide]:
    return [
        {"slide_type": "intro", "heading": cover, "body": "Leia com calma."},
        *middle,
        {"slide_type": "cta", "heading": "Salve", "body": last},
    ]


def _one_list(cover: str, count: int = 4, last: str = "Salve e revise.") -> list[Slide]:
    """The usual seven slides: a list, three slides on it and what to do."""
    middle = [_list("summary", count), *_content(3), _list("closing", 3)]
    return _deck(cover, middle, last)


def _titles(slides: list[Slide]) -> tuple[object, object]:
    return slides[0]["heading"], slides[-1]["body"]


@pytest.mark.parametrize(
    ("cover", "count", "settled"),
    [
        ("6 ajustes para a bateria", 4, "4 ajustes para a bateria"),
        ("Seis ajustes para a bateria", 4, "Quatro ajustes para a bateria"),
        ("Os 5 erros do bolo", 4, "Os 4 erros do bolo"),
        ("Bolo solado: 5 erros", 4, "Bolo solado: 4 erros"),
        ("Pare. Corrija os cinco erros.", 4, "Pare. Corrija os quatro erros."),
        ("Quatro hábitos simples", 3, "Três hábitos simples"),
        ("<strong>6</strong> dicas de forno", 4, "<strong>4</strong> dicas de forno"),
        ("7 quick tips for you", 4, "4 quick tips for you"),
        ("5 formas de assar melhor", 4, "4 formas de assar melhor"),
    ],
)
def test_the_list_gives_the_number(cover: str, count: int, settled: str) -> None:
    """Scenario: The items are one list"""
    slides = with_true_announcements(_one_list(cover, count))
    assert slides[0]["heading"] == settled
    assert false_announcements(slides) == ()


def test_the_last_slide_repeats_the_true_number() -> None:
    """Scenario: The items are one list"""
    last = "O detalhe é que 6 ajustes rápidos somem na correria."
    slides = with_true_announcements(_one_list("6 ajustes para a bateria", last=last))
    assert _titles(slides) == ("4 ajustes para a bateria", last.replace("6", "4"))


def test_a_list_that_counts_the_same_thing_gives_the_number() -> None:
    """Scenario: The items are one list"""
    middle = [
        _list("summary", 4),
        *_content(3),
        _list("closing", 3, "Comece pelos três hábitos"),
    ]
    slides = with_true_announcements(_deck("A mira pede cinco hábitos", middle))
    assert slides[0]["heading"] == "A mira pede três hábitos"


@pytest.mark.parametrize(
    ("cover", "slides", "settled"),
    [("Seis erros do bolo", 5, "Cinco erros do bolo"), ("4 fatos", 2, "3 fatos")],
)
def test_the_slides_give_the_number(cover: str, slides: int, settled: str) -> None:
    """Scenario: The items are one on each slide"""
    middle = [*_content(slides), _list("summary", 3)]
    assert with_true_announcements(_deck(cover, middle))[0]["heading"] == settled


@pytest.mark.parametrize(
    "slides",
    [
        _one_list("4 ajustes para a bateria"),
        _one_list("3 ajustes para a bateria"),
        _deck("5 fatos da obra", [*_content(5), _list("summary", 3)]),
        _deck("4 fatos da obra", [*_content(5), _list("summary", 3)]),
        _deck("4 dicas", _content(4)),
    ],
)
def test_a_number_that_is_delivered_stays(slides: list[Slide]) -> None:
    """Scenario: The carousel delivers the number"""
    assert false_announcements(slides) == ()
    assert with_true_announcements(slides) == slides


@pytest.mark.parametrize(
    "title",
    ["Assar demais: quinto erro", "Mistake five: too long", "5. Assar demais"],
)
def test_a_numbered_title_delivers(title: str) -> None:
    """Scenario: The slides number their items"""
    middle = [*_content(4), _list("summary", 3, title)]
    assert false_announcements(_deck("5 erros do bolo", middle)) == ()


@pytest.mark.parametrize(
    "text",
    [
        "R$ 6 a menos na conta",
        "$6 dicas",
        "Em 1750 abriu a obra",
        "Bateria 60% maior",
        "6% dos erros somem",
        "Você tem 6 dias para pedir",
        "Pronto em 6 passos rápidos",
        "1 em cada 6 erros vem do forno",
        "3 em cada 6 pessoas erram",
        "Mais de 6 erros comuns",
        "De 5 a 6 erros por dia",
        "Os 6 passos do Banco Central",
        "A lei pune 6 erros de cadastro",
        "Seis mudanças na lei do seguro",
        "Six rules changed this year",
        "Aos 61, eu ensino receitas",
        "“6 erros” virou meme",
        "Seis bancos mudam juros",
    ],
)
def test_a_number_that_promises_nothing_stays(text: str) -> None:
    """Scenario: A number that is no promise of items stays"""
    slides = _one_list(text, last=text)
    assert with_true_announcements(slides) == slides


@pytest.mark.parametrize("place", ["slide", "point"])
def test_a_reported_fact_stays(place: str) -> None:
    """Scenario: A quoted fact stays"""
    slides = _one_list("Seis erros derrubaram o sistema")
    fact = "O relatório aponta seis erros no sistema."
    if place == "slide":
        slides[2]["body"] = fact
    else:
        slides[1]["summary_points"] = _points(4, fact)
    assert with_true_announcements(slides) == slides


@pytest.mark.parametrize(
    ("text", "stays"),
    [
        ("Confira estes cinco pontos: leite, forno, forma, ovo e tempo.", True),
        ("Check these five points: milk, oven, pan, eggs, and time.", True),
        ("Confira estes cinco pontos: leite e forno.", False),
        ("Confira estes cinco pontos com calma.", False),
    ],
)
def test_a_sentence_that_names_its_items(text: str, stays: bool) -> None:
    """Scenario: The sentence names the items itself"""
    slides = _one_list("Um bolo leve", last=text)
    assert (with_true_announcements(slides) == slides) is stays


def test_an_empty_list_is_waited_for() -> None:
    """Scenario: A list without its points is waited for"""
    slides = _one_list("4 ajustes para a bateria")
    del slides[1]["summary_points"]
    assert false_announcements(slides) == ()


def test_some_slides_are_not_judged() -> None:
    """Scenario: One slide alone is not judged"""
    cover, *others = _one_list("6 ajustes para a bateria")
    assert false_announcements([cover]) == false_announcements(others) == ()


_EN = {
    "Olhe o forno": "Watch the oven",
    "O plano": "The whole plan",
    "Salve": "Save this",
    "Fica mais leve.": "It gets lighter.",
}


def _english(slide: Slide, cover: str) -> Slide:
    made = {**slide, "heading": _EN.get(str(slide["heading"]), cover)}
    return {**made, "body": "You read this one with care and keep it close to you."}


def _localized(portuguese: str, english: str) -> list[Slide]:
    slides = [
        {**each, "body": "Eu leio isto com calma e guardo tudo bem perto de mim."}
        for each in _one_list(portuguese)
    ]
    return [
        {
            "slide_index": number,
            "slide_type": each["slide_type"],
            "presentation_pt": each,
            "presentation_en": _english(each, english),
        }
        for number, each in enumerate(slides, 1)
    ]


def _covers(slides: list[Slide]) -> tuple[object, object]:
    first = cast(dict[str, dict[str, object]], slides[0])
    return first["presentation_pt"]["heading"], first["presentation_en"]["heading"]


_BOTH = ("Seis ajustes para a bateria", "Six adjustments for your battery")
_TRUE = ("Quatro ajustes para a bateria", "Four adjustments for your battery")


def test_both_languages_are_named_and_not_held() -> None:
    """Scenario: Named in both languages"""
    report = validate_localized_slides(_localized(*_BOTH), policy_version=POLICY_V4)
    found = [each for each in report.violations if each.code == _CODE]
    assert [(each.slide_index, each.locale, each.field) for each in found] == [
        (1, "pt", "heading"),
        (1, "en", "heading"),
    ]
    assert all("shows 4 of them, not 6" in each.message for each in found)
    assert not any(each.is_blocker for each in found)


def test_an_older_contract_is_not_checked() -> None:
    report = validate_localized_slides(
        _localized(*_BOTH), policy_version="hero_lower_third_v1"
    )
    assert _CODE not in {each.code for each in report.violations}


async def test_the_gate_repair_settles_the_cover() -> None:
    """Scenario: The repair settles both languages"""
    state: dict[str, object] = {
        "presentation_policy_version": POLICY_V4,
        "localized_slides": _localized(*_BOTH),
    }
    writer = FakeRepairer({})
    updates = await repair_blocked_content_gate(
        state, {}, GateRepairContext(writer, compare=True)
    )
    assert _covers(cast(list[Slide], updates["localized_slides"])) == _TRUE
    asked = {target for call in writer.calls for target in call}
    assert not {"1:pt:heading", "1:en:heading"} & asked


def test_the_autofix_settles_the_cover() -> None:
    """Scenario: The repair settles both languages"""
    context = AutofixContext(policy=load_presentation_policy(POLICY_V4))
    plan = plan_autofix(_localized(*_BOTH), context)
    assert plan.changed
    assert _covers(plan.records) == _TRUE


@pytest.mark.parametrize(
    ("english", "settled"),
    [
        ("Can 6 settings make a difference?", "Can 4 settings make a difference?"),
        ("Do six adjustments help?", "Do four adjustments help?"),
        ("Settings for a $6 battery", "Settings for a $6 battery"),
        ("Settings in 6 minutes", "Settings in 6 minutes"),
        ("6 settings, 6 friends", "6 settings, 6 friends"),
    ],
)
def test_the_translation_follows(english: str, settled: str) -> None:
    """Scenario: One language says it another way"""
    slides = settle_announcements(_localized(_BOTH[0], english))
    assert _covers(slides) == (_TRUE[0], settled)


def test_the_portuguese_follows_too() -> None:
    """Scenario: One language says it another way"""
    slides = settle_announcements(_localized("Será que 6 ajustes ajudam?", _BOTH[1]))
    assert _covers(slides) == ("Será que 4 ajustes ajudam?", _TRUE[1])


def test_a_place_said_in_one_language_counts_for_both() -> None:
    """Scenario: The slides number their items"""
    slides = _localized("Seis erros do bolo", "Six mistakes with cake")
    pt = cast(Slide, slides[4]["presentation_pt"])
    pt["heading"] = "Forno frio: sexto erro"
    assert settle_announcements(slides) == slides
