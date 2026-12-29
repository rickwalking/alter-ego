"""A text that ends on a number is whole.

Gherkin: tests/features/list_slides_fit_ae0790.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.copy_hygiene_text import (
    item_split_detail,
    truncation_detail,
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
