"""Which phrases of a voice are named when an English text keeps them.

Gherkin: tests/features/voice_phrases_translated_ae0798.feature
"""

from __future__ import annotations

import pytest

from rag_backend.domain.voice_phrases import left_phrases

pytestmark = pytest.mark.unit

VOICE = ("minha querida", "gente")


# Scenario: A form of address left in the English text
@pytest.mark.parametrize(
    ("portuguese", "english", "left"),
    [
        ("Gente, olhem a panela.", "Gente, look at the pan.", ["gente"]),
        ("Olhem. Gente, é a panela.", "Look. Gente, it is the pan.", ["gente"]),
        ("Gente! Olhem.", "<strong>Gente</strong>! Look.", ["gente"]),
        ("GENTE, OLHEM.", "GENTE, LOOK.", ["gente"]),
        ("Minha querida, mexa.", "Minha querida, stir it.", ["minha querida"]),
        ("Mexa, minha querida.", "Stir it, minha  querida.", ["minha querida"]),
        ("Mexa.", "MY TIP, MINHA QUERIDA", ["minha querida"]),
        (
            "Gente, mexa, minha querida.",
            "Gente, stir it, minha querida.",
            ["minha querida", "gente"],
        ),
        ("Gente, olhem a panela.", "Folks, look at the pan.", []),
        ("Minha querida, mexa.", "My dear, stir it.", []),
        ("", "", []),
    ],
)
def test_a_phrase_left(portuguese: str, english: str, left: list[str]) -> None:
    assert left_phrases(portuguese, english, VOICE) == left


# Scenario: Words that belong in the English text
@pytest.mark.parametrize(
    "english",
    [
        "The song Minha Querida plays while it cools.",
        "Minha Querida is the name of her shop.",
        "Read the magazine Gente, it is good.",
        'She calls everyone "minha querida" and smiles.',
        "She says \u201cminha querida\u201d and smiles.",
        "Follow @gente, #gente and gente.com, they are good.",
        "Gente-style cooking, step by step.",
        "Gentes, they say.",
        "The word gente, here, means people.",
        "Gente is a word for people.",
    ],
)
def test_names_quotes_and_handles_stay(english: str) -> None:
    assert left_phrases("Gente, minha querida.", english, VOICE) == []


# Scenario: Words that belong in the English text
def test_a_dish_stays() -> None:
    portuguese = "Gente, o brigadeiro e o pudim."
    english = "Brigadeiro, pudim and pão de queijo, folks."
    assert left_phrases(portuguese, english, VOICE) == []


# Scenario: A word both languages use
@pytest.mark.parametrize(
    "english",
    ["That works for real, every time.", "Real numbers, no guess.", "It is, real."],
)
def test_a_shared_word_stays(english: str) -> None:
    assert left_phrases("Isso é real, sem chute.", english, ["real"]) == []


# Scenario: A word both languages use
def test_an_unclear_word_needs_the_portuguese_text() -> None:
    assert left_phrases("Olhem a panela.", "Real, look at the pan.", ["real"]) == []


# Scenario: An English phrase of the voice
@pytest.mark.parametrize("phrase", ["hot take", "what stayed with me", "ship it"])
def test_an_english_phrase_stays(phrase: str) -> None:
    text = f"{phrase.capitalize()}, as I say."
    assert left_phrases(text, text, [phrase]) == []


# Scenario: A word both languages use
def test_the_letters_before_a_hyphen_are_no_portuguese_word() -> None:
    text = "My e-commerce grew."
    assert left_phrases(text, text, ["e-commerce"]) == []


# Scenario: The phrases are those of the voice
@pytest.mark.parametrize("phrases", [(), ("", " ; "), ("na prática",)])
def test_another_voice_names_nothing(phrases: tuple[str, ...]) -> None:
    assert left_phrases("Gente, olhem.", "Gente, look.", phrases) == []


def test_several_phrases_in_one_line() -> None:
    assert left_phrases(
        "Em regra, minha querida.",
        "Em regra, my dear, apolice first.",
        ["em regra; apólice\nminha querida", "em regra."],
    ) == ["em regra", "apólice"]
