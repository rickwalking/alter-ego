"""Which language a short text is in.

Feature: equal_languages_ae0781.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.copy_hygiene_text import (
    wrong_language_detail,
)
from rag_backend.domain.text_language import reads_as_english, reads_as_portuguese


@pytest.mark.parametrize(
    "title",
    [
        "I mistook a polished presentation for trust",
        "I began asking what had actually been useful",
        "The work improved when approval stopped being my evidence",
        "Impressing less could strengthen the relationship",
        "Don\u2019t trust the demo",
    ],
)
def test_an_english_title_is_read(title: str) -> None:
    assert reads_as_english(title)
    assert not reads_as_portuguese(title)


@pytest.mark.parametrize(
    "title",
    [
        "Quando eu parei de agradar",
        "O que você ainda não perguntou",
        "Agora busco utilidade antes de polir",
    ],
)
def test_a_portuguese_title_is_read(title: str) -> None:
    assert reads_as_portuguese(title)
    assert not reads_as_english(title)


# Scenario: Names and terms both languages use are allowed
@pytest.mark.parametrize(
    "text",
    [
        "",
        "Machine learning",
        "Human in the loop",
        "Human-in-the-loop",
        "State of the art",
        "Prompt engineering for teams",
        "The New York Times",
        "Banco do Brasil",
        "O livro The Lean Startup mudou meu time",
        'O e-mail dizia "I don\u2019t know what you mean"',
        "Claude Code no terminal",
        "GPT-5 vs Claude 5",
        "Veja em what-is-this.example.com",
        "Rio de Janeiro travel plan",
    ],
)
def test_a_name_or_a_shared_term_is_no_sign(text: str) -> None:
    assert not reads_as_english(text)
    assert not reads_as_portuguese(text)


def test_a_shared_term_does_not_hold_a_slide() -> None:
    assert wrong_language_detail("Human in the loop", portuguese=True) == ""
    assert wrong_language_detail("The end of the demo", portuguese=True) != ""
