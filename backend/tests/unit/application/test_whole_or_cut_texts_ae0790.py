"""Which titles and texts are whole, and which are cut in half.

Gherkin: tests/features/list_slides_fit_ae0790.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.copy_hygiene_text import (
    truncation_detail,
)
from rag_backend.application.services.carousel.item_split_text import (
    item_split_detail,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_validation import (
    ValidatePayloadCommand,
    validate_slide_payload,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("whole", "cut", "word"),
    [
        ("Inaugurada em 1750", "Inaugurada em", "em"),
        ("Inaugurated in 1750", "Inaugurated in", "in"),
        ("Corte de 30%", "Corte de", "de"),
        ("Inaugurada em **1750**", "Inaugurada **em**", "em"),
    ],
)
def test_a_title_ending_on_a_number_is_whole(whole: str, cut: str, word: str) -> None:
    """Scenario: A title that ends on a number is whole"""
    assert item_split_detail(whole) == ""
    assert item_split_detail(cut) == f'title ends on "{word}"'


def test_a_sentence_ending_on_a_number_is_whole() -> None:
    assert truncation_detail("A forma atual do aqueduto é de 1750.") == ""
    assert truncation_detail("A forma atual do aqueduto é de.") == 'ends on "de"'


_CUT_POINTS = [
    ("Mexer demais pode", "Ser um dos vilões.", "pode"),
    ("O preparo anterior ao", "Forno influencia o resultado.", "ao"),
    ("Dê atenção à", "Mistura do óleo.", "à"),
    ("Overmixing can", "Being one of the culprits.", "can"),
    ("Mixing should", "**Be** gentle.", "should"),
    ("Look into", "The bowl.", "into"),
]


@pytest.mark.parametrize(("title", "body", "word"), _CUT_POINTS)
def test_a_title_waiting_for_its_rest_is_cut(title: str, body: str, word: str) -> None:
    """Scenario: A title that stops before the word it needs is held"""
    assert item_split_detail(title, body) == f'title ends on "{word}"'


@pytest.mark.parametrize(
    ("title", "body"),
    [
        ("Faça o que pode", "Uma fornada por vez já basta."),
        ("Do what you can", "One batch at a time is enough."),
        ("Use a trash can", "Empty it every day."),
        ("Mexer demais pode", ""),
        ("Pode mexer", "Ser gentil ajuda."),
        ("Quem deve", "Serve a massa ainda morna."),
    ],
)
def test_a_title_may_end_on_such_a_verb(title: str, body: str) -> None:
    assert item_split_detail(title, body) == ""


def test_the_check_reads_a_title_with_its_own_text() -> None:
    point = {"icon_name": "brain", "title": "Mexer demais pode"}
    points = [
        {**point, "body": "Pesar a massa inteira."},
        {**point, "body": "O bolo sola antes do forno."},
    ]
    payload = {"slide_type": "summary", "heading": "Revise", "summary_points": points}
    report = validate_slide_payload(
        ValidatePayloadCommand(
            payload=payload,
            slide_index=2,
            locale="pt",
            policy=load_presentation_policy("hero_lower_third_v5"),
        )
    )
    held = [each.field for each in report if each.code == "structured_item_split"]
    assert held == ["summary_points[0].title"]
