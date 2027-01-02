"""What a contract lets the writers write fits every slide design.

Gherkin: tests/features/text_fits_design_ae0830.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.application.services.carousel_template.families.contract import (
    DrawnSlide,
    FamilySlide,
    Picture,
    Point,
    SlideKind,
    first_that_fits,
)
from rag_backend.application.services.carousel_template.families.legenda_de_filme.credits import (
    CREDITS,
)
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from tests.support.family_limits import CONTRACTS, Written, refused, written

_FILM = "legenda_de_filme"


# Scenario: The longest slide of each type fits
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("contract", CONTRACTS)
@pytest.mark.parametrize("language", ["pt", "en"])
def test_the_longest_slides_fit(family: str, contract: str, language: str) -> None:
    for start, part in ((0, 1.0), (1, 1.0), (2, 0.7)):
        given = Written(contract, language, start, part)
        assert refused(FAMILIES[family], given) == set()


_SHORT = FamilySlide(
    SlideKind.POINTS,
    "A resposta está nos riscos escritos na apólice",
    "Antes de contar com a proteção, veja o que está escrito na apólice. Cada evento "
    "depende do risco previsto no documento.",
    points=(
        Point(
            "Alagamento e inundação podem fazer parte da proteção",
            "A condição é que esses riscos constem na apólice contratada.",
        ),
        Point(
            "Vendaval e danos elétricos também dependem do contrato",
            "Esses eventos ficam protegidos somente quando estão entre os riscos "
            "contratados.",
        ),
        Point(
            "Enchente pode indenizar prejuízos da casa",
            "Essa possibilidade existe quando a cobertura para o risco foi contratada.",
        ),
    ),
    language="pt",
    source="Portal do seguro",
    number=2,
    total=8,
)


# Scenario: A shorter list is not refused for a rounding
def test_a_hair_over_its_room_is_no_refusal() -> None:
    drawn = FAMILIES[_FILM].draw(_SHORT)
    assert (drawn.fits, drawn.composition) == (True, "creditos")


# Scenario: A carousel that had room keeps its composition
@pytest.mark.parametrize("part", [1.0, 0.8, 0.6])
def test_the_rounding_is_allowed_for_last(part: float) -> None:
    plain = CREDITS[: len(CREDITS) // 2]
    for points in (3, 4):
        made = written(Written("educational_v2", part=part), "summary", points)
        slide = replace(
            _SHORT,
            heading=made.heading,
            body=made.body,
            picture=Picture("images/slide_2.jpg"),
            points=tuple(
                Point(each["title"], each["body"]) for each in made.summary_points or []
            ),
            turn=1,
        )
        before = first_that_fits(slide, plain)
        assert before.fits
        assert FAMILIES[_FILM].draw(slide) == before


# Scenario: A design without room for its contract is found
def test_a_design_without_room_is_found() -> None:
    family = FAMILIES[_FILM]

    def narrow(slide: FamilySlide) -> DrawnSlide:
        drawn = family.draw(slide)
        return replace(drawn, fits=drawn.fits and len(slide.points) < 4)

    found = refused(replace(family, draw=narrow), Written(CONTRACTS[0]))
    assert found == {("summary", 4), ("content", 4), ("closing", 4)}


# Scenario: A design without room for its contract is found
def test_a_contract_with_more_room_than_a_design_is_found() -> None:
    found = refused(FAMILIES["a_rua_abre"], Written(CONTRACTS[0], part=1.6))
    assert ("summary", 4) in found
