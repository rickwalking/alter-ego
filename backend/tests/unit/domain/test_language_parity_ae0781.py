"""Whether two texts say the same.

Feature: equal_languages_ae0781.feature
"""

from __future__ import annotations

import pytest

from rag_backend.domain.language_parity import difference, is_copied, is_name

_LONG = (
    "Eu meço o tempo de cada revisão, anoto o que mudou e comparo com a semana antes."
)


@pytest.mark.parametrize(
    ("portuguese", "english"),
    [
        # Scenario: A figure written in words is the same figure
        ("Siga 3 passos", "Follow three steps"),
        ("Três passos", "3 steps"),
        ("Custa 1.500 reais", "It costs 1,500 reais"),
        ("Subiu 2,50%", "It rose 2.5%"),
        ("Em março de 2026", "In March 2026"),
        ("Rodei na **H200**", "I ran it on an <strong>H100</strong>"),
        ("Você confia?", "Do you trust it?"),
        (_LONG, "I time each review, note what changed and compare it with last week."),
        ("Curto.", "A bit longer than that."),
    ],
)
def test_texts_that_say_the_same(portuguese: str, english: str) -> None:
    assert difference(portuguese, english) == ""


# Scenario: Texts that give other figures are pointed out
def test_other_figures_are_named() -> None:
    said = difference("Cortei 40% do tempo", "I cut 60% of the time")

    assert "40" in said
    assert "60" in said


@pytest.mark.parametrize(
    ("portuguese", "english"),
    [
        ("Você já testou isso?", "I tested this already."),
        ("Eu testei isso.", "Did you test this?"),
        (_LONG, "I time each review."),
        ("Eu meço.", _LONG),
        ("Cortei o tempo", "I cut 60% of the time"),
    ],
)
def test_a_part_only_one_language_has(portuguese: str, english: str) -> None:
    assert difference(portuguese, english) != ""


# Scenario: A name is the same in both languages
@pytest.mark.parametrize(
    "name", ["Claude Code", "Banco do Brasil", "2026", "**GitHub**"]
)
def test_a_name_is_not_a_copy(name: str) -> None:
    assert is_name(name)
    assert not is_copied(name, name)


def test_a_copied_sentence_is_a_copy() -> None:
    assert is_copied("Revise o **pedido**", "revise o <strong>pedido</strong>")
    assert not is_copied("Revise o pedido", "Review the request")
    assert not is_copied("", "")


# Scenario: A figure written with its scale is the same figure
@pytest.mark.parametrize(
    ("portuguese", "english"),
    [
        ("8 mil pessoas", "8,000 people"),
        ("8 mil pessoas", "8k people"),
        ("5 mil pessoas", "five thousand people"),
        ("mil pessoas", "1,000 people"),
        ("1,5 milhão", "1.5 million"),
        ("1,5 milhão", "1,500,000"),
        ("R$ 1.500.000", "R$ 1.5M"),
        ("um milhão", "1,000,000"),
        ("dois milhões", "2 million"),
        ("500 mil", "half a million"),
        ("meio milhão", "500,000"),
        ("2 bi", "2 billion"),
        ("2 bilhões", "2bn"),
        ("3 trilhões", "3T"),
    ],
)
def test_a_scale_is_part_of_the_figure(portuguese: str, english: str) -> None:
    assert difference(portuguese, english) == ""
    assert difference(english, portuguese) == ""


@pytest.mark.parametrize(
    ("portuguese", "english"),
    [
        ("8 mil pessoas", "80,000 people"),
        ("8 mil pessoas", "8 people"),
        ("1,5 milhão", "15 million"),
        ("2 bilhões", "2 million"),
        ("8 m de altura", "8M high"),
    ],
)
def test_another_scale_is_another_figure(portuguese: str, english: str) -> None:
    assert "figures" in difference(portuguese, english)
