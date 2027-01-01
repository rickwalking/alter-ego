"""The room that accents and tails of the narrow capitals have.

Gherkin: tests/features/eco_design_ae0822.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families.eco.marks import (
    marks_of,
)
from rag_backend.application.services.carousel_template.families.eco.ridge import (
    Node,
    Ridge,
)
from rag_backend.application.services.carousel_template.families.eco.standing import (
    Stand,
    standing,
)
from tests.support.family_deck import family_project

_CAPITAL, _ASCENT, _DESCENT = 0.844, 1.105, 0.211
_REAL = {"É": 1.125, "À": 1.125, "Ê": 1.094, "Ã": 1.0, "Õ": 1.0, "Ü": 0.969}
"""How high the letters of Six Caps go, measured in the exporter's browser."""

_CEDILLA = 0.204
_FAT_TAIL = 0.065
"""How far a ``p`` of the title above goes out of its last line."""

_LETTER = re.compile(
    r'translate\([\d.]+ ([\d.]+)\) scale\([\d.]+ ([\d.]+)\)">(.)</text>'
)


def _tops(markup: str) -> dict[str, float]:
    """Where the ink of each letter starts."""
    return {
        letter: float(foot) - _REAL.get(letter, _CAPITAL) * 100 * float(tall)
        for foot, tall, letter in _LETTER.findall(markup)
    }


# Scenario: Accents have room of their own
@pytest.mark.parametrize("word", ["prêmio", "ação", "opções", "é já", "às pressas"])
def test_an_accent_stays_under_the_text_above_it(word: str) -> None:
    level = Ridge((Node(0, 800), Node(1080, 800)))
    stand = Stand(level, 70, 1010, 300)
    tops = _tops(standing(word, stand))
    assert set(tops) == set(word.upper()) - {" "}
    assert min(tops.values()) >= stand.top - stand.over - 1


# Scenario: Accents have room of their own
@pytest.mark.parametrize(
    ("heading", "lines"),
    [("O prêmio é seu", 1), ("O prêmio é o que você paga pelo seguro", 2)],
)
def test_the_statement_keeps_clear_of_its_title(heading: str, lines: int) -> None:
    slide = SlideData(2, "content", heading, "Na apólice, o **prêmio** é seu.")
    page = run_design(
        replace(family_project("eco"), slide_count=1),
        [slide],
        template=CarouselTemplateBuilder(),
        language="pt",
    )
    found = re.search(
        r'<h2 class="fat title"[^>]*data-room="([\d.]+)"[^>]*top:([\d.]+)px'
        r"[^>]*font-size:(\d+)px",
        page,
    )
    assert found is not None
    height, top, size = map(float, found.groups())
    assert round(height / (size * 0.98)) == lines
    tail = top + height + _FAT_TAIL * size
    assert min(_tops(page).values()) >= tail + 10


# Scenario: Accents have room of their own
@pytest.mark.parametrize("text", ["É já", "Ação", "Prêmio", "Órgãos", "O corretor"])
def test_lines_of_narrow_letters_do_not_meet(text: str) -> None:
    marks = marks_of(text)
    ink = max(_REAL.get(each, _CAPITAL) for each in text.upper())
    tail = _CEDILLA if "ç" in text else 0
    assert marks.leading - tail - ink > 0
    half = (_ASCENT + _DESCENT - marks.leading) / 2
    assert _ASCENT - half + marks.above(marks.leading) >= ink
    assert _DESCENT - half + marks.below(marks.leading) >= tail


# Scenario: Accents have room of their own
def test_a_text_without_marks_is_set_as_before() -> None:
    plain = marks_of("O corretor")
    assert (plain.over, plain.under, plain.leading) == (0, 0, 1.22)
    assert plain.above(1.22) == plain.below(1.22) == 0
    assert marks_of("e\u0301") == marks_of("é") == marks_of("È")
    assert marks_of("ê").over < marks_of("é").over
    assert marks_of("ç").over == 0 < marks_of("ç").under
