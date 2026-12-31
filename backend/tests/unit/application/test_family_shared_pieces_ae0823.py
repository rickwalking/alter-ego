"""What several design families share: signatures, rows of numbers and scene colours.

Gherkin: tests/features/slide_design_families_ae0792.feature and
tests/features/o_vale_acende_ae0821.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.application.services.carousel_template.families.kit import (
    BLACK,
    WHITE,
    Brand,
    Face,
    NumberRow,
    Place,
    Point,
    SetText,
    Type,
    away_from,
    signed_up,
)
from rag_backend.application.services.carousel_template.families.scenery.colors import (
    light_paper,
    loud_color,
    seen_between,
    soft_color,
)

_TYPE = Type(Face("Fraunces", 800, "fraunces-800.json"), 1.0, 50, 20)
_UNDER = Place(80, 900, 600)
_BRAND = Brand(
    deep="#17455a",
    bright="#ffd24a",
    strong="#a03020",
    accent="#ff8a6b",
    pale="#c3dcd9",
    paper="#fff4e4",
    own="#ffd24a",
)
_FITS, _CUT = SetText(40, 1, 40), SetText(40, 3, 120, fits=False)


def _tops(markup: str) -> list[float]:
    return [float(each) for each in re.findall(r"top:([\d.]+)px", markup)]


# Scenario: The last slide is signed by who signs the carousel
def test_a_signature_is_stacked_from_its_foot_up() -> None:
    lines = [("site", "ana.example", _TYPE), ("name", "Ana & Rui", _TYPE)]
    markup, start = signed_up(lines, _UNDER, 10)
    assert _tops(markup) == [790, 850]
    assert start == 780
    assert markup.index("Ana &amp; Rui") < markup.index("ana.example")
    assert 'class="site"' in markup
    assert 'class="name"' in markup
    assert markup.count("left:80px") == markup.count("font-size:50px") == 2


# Scenario: The last slide is signed by who signs the carousel
def test_a_missing_line_of_a_signature_takes_no_room() -> None:
    known = ("name", "Ana", _TYPE)
    with_gap = signed_up([("site", "", _TYPE), known], _UNDER, 10)
    assert with_gap == signed_up([known], _UNDER, 10)
    assert signed_up([], _UNDER, 10) == ("", 900)


# Scenario: The longest texts fit
@pytest.mark.parametrize("cut", range(3))
def test_a_row_of_numbers_fits_only_with_all_its_texts(cut: int) -> None:
    value, label, detail = (_CUT if at == cut else _FITS for at in range(3))
    point = Point("40%", "of all")
    assert NumberRow(point, _FITS, _FITS, _FITS).fits
    assert not NumberRow(point, value, label, detail).fits


# Scenario: The company's own colours light the valley
def test_a_colour_that_is_seen_is_taken_as_it_is() -> None:
    offered = (_BRAND.accent, _BRAND.bright, _BRAND.pale)
    for color in offered:
        assert loud_color(_BRAND, BLACK, color.__eq__) == color
    assert loud_color(_BRAND, BLACK, lambda _: True) == _BRAND.own


# Scenario: A loud colour that hides the houses gives way
def test_a_loud_colour_nobody_sees_is_moved_until_it_is_seen() -> None:
    dark = replace(_BRAND, accent="#200000", bright="#101010", pale="#001020")
    dark = replace(dark, own="#200000")
    is_seen = away_from({BLACK: 4})
    found = loud_color(dark, BLACK, is_seen)
    assert is_seen(found)
    assert found not in (dark.accent, WHITE)


# Scenario: The company's own colours light the valley
def test_paper_is_whitened_only_where_that_saves_the_dark_colour() -> None:
    assert light_paper(_BRAND) == _BRAND.paper
    grey = replace(_BRAND, deep="#707070", paper="#e8e8e8")
    is_read = away_from({grey.deep: 4.5})
    assert not is_read(grey.paper)
    assert is_read(light_paper(grey))
    too_light = replace(_BRAND, deep="#c0c0c0")
    assert light_paper(too_light) == _BRAND.paper


# Scenario: The accent that was chosen is the one that is drawn
def test_a_vivid_colour_needs_less_contrast_than_a_grey_one() -> None:
    is_seen = seen_between(WHITE, BLACK, (1.35, 2.4))
    assert is_seen("#ffe14d")
    assert not is_seen("#e6e2e2")
    assert not is_seen("#ffff66")
    assert not is_seen("#101010")


# Scenario: The accent that was chosen is the one that is drawn
def test_a_soft_colour_like_the_loud_one_gives_way_to_a_tint() -> None:
    assert soft_color(_BRAND, _BRAND.accent) == _BRAND.pale
    tint = soft_color(_BRAND, _BRAND.pale)
    assert tint not in (_BRAND.pale, _BRAND.deep, WHITE)
    assert away_from({_BRAND.deep: 4.5})(tint)
