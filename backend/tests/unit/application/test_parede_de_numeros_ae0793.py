"""What only the wall of numbers does: figures by their size, photos in a chart.

Gherkin: tests/features/slide_design_families_ae0792.feature
"""

from __future__ import annotations

import re

import pytest

from rag_backend.application.services.carousel_template.families.parede_de_numeros.numbers import (
    shares,
)
from tests.support.family_deck import DeckCase, draw_family

_FAMILY = "parede_de_numeros"


def _slides(*, pictures: bool) -> list[str]:
    page = draw_family(_FAMILY, DeckCase(pictures=pictures))
    return page.split('<div class="ig-post">')[1:]


# Scenario: A figure is as large as its number
@pytest.mark.parametrize(
    "values",
    [
        ["27%", "152%", "290%"],
        ["R$ 1.000", "R$ 1.974", "R$ 3.896"],
        ["$1,000", "$1,974.50", "$3,896"],
        ["0,5%", "1,75%", "2%"],
    ],
)
def test_figures_grow_with_their_numbers(values: list[str]) -> None:
    found = shares(values)
    assert found == sorted(found)
    assert found[0] < found[1] < found[2] == 1


# Scenario: A figure is as large as its number
@pytest.mark.parametrize(
    "values",
    [
        ["12", "R$ 9", "40 min"],
        ["3x", "muito", "5x"],
        ["2 a 3", "4 a 5"],
        ["0%", "0%"],
        [],
    ],
)
def test_numbers_that_do_not_compare_are_alike(values: list[str]) -> None:
    assert shares(values) == [1] * len(values)


# Scenario: A figure is as large as its number
def test_the_largest_figure_of_a_slide_is_the_greatest() -> None:
    sizes = shares(["290%", "27%"])
    assert sizes[0] == 1
    assert sizes[1] == pytest.approx(0.42 + 0.58 * 27 / 290)


# Scenario: A photo is seen through the chart
def test_a_photo_is_cut_to_the_chart() -> None:
    drawn = _slides(pictures=True)
    for slide in (drawn[0], drawn[2]):
        assert 'class="place cut"' in slide
        assert re.search(r"--shape:polygon\((\d+px -?\d+px,?)+\)", slide)
        assert "<polygon" not in slide


# Scenario: A photo is seen through the chart
def test_without_a_photo_the_chart_is_drawn() -> None:
    drawn = _slides(pictures=False)
    for slide in (drawn[0], drawn[2]):
        assert '<polygon class="hot"' in slide
        assert "--shape" not in slide
