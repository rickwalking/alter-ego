"""A closing slide has one list of points, the same in both languages.

Gherkin: tests/features/list_slides_fit_ae0790.feature
"""

from __future__ import annotations

from copy import deepcopy
from typing import cast

import pytest

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
    slide_with_copy,
)
from rag_backend.application.services.carousel.closing_actions import stored_closing
from rag_backend.application.services.carousel.editorial_distribution_persist import (
    _merged_extras,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    SlideDataFromDraftInput,
    _slide_data_from_draft,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    build_localized_slide,
)
from rag_backend.application.services.carousel.types import SlideData, pack_extras
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    open_deck,
    slide_issues,
)
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

CLOSING = "closing"
ACTIONS = "actions"
FEATURES = "features"
ENGLISH = "translation_en"
POINT_EMPTY = "point_empty"
Items = list[dict[str, object]]
PT: Items = [
    {"icon_name": "wrench", "title": "Meça o calor", "body": "Use um termômetro."},
    {"icon_name": "clock", "title": "Espere esfriar", "body": "Dez minutos bastam."},
]
DRAWN: Items = [
    {"icon_name": "wrench", "title": "Measure the heat", "body": "Use a thermometer."},
    {"icon_name": "clock", "title": "Let it cool", "body": "Ten minutes are enough."},
]
OLDER: Items = [
    {"icon_name": "wrench", "title": "Check the heat", "body": "Use a thermometer."},
    {"icon_name": "clock", "title": "Wait an hour", "body": "Ten minutes are enough."},
]


def _data(*, corrected: bool) -> SlideData:
    """The closing slide on its way to the row, its translation made before."""
    draft: dict[str, object] = {
        "slide_index": 6,
        "slide_type": CLOSING,
        "heading": "O que fazer agora",
        "presentation_pt": {"heading": "O que fazer agora", "body": "", ACTIONS: PT},
    }
    if corrected:
        draft["presentation_en"] = {
            "heading": "What to do now",
            "body": "",
            ACTIONS: DRAWN,
        }
    return _slide_data_from_draft(
        SlideDataFromDraftInput(
            draft=draft,
            slide_number=6,
            slide_type=CLOSING,
            translations_en={6: {"heading": "What to do now", ACTIONS: OLDER}},
        )
    )


def _with_closing(translation: dict[str, object]) -> list[CarouselSlide]:
    """A finished carousel whose closing slide has ``translation``."""
    rows = slide_rows(new_project(None))
    closing = next(row for row in rows if row.slide_type == CLOSING)
    closing.extras = {
        **(closing.extras or {}),
        FEATURES: deepcopy(PT),
        ENGLISH: {"heading": "What to do now", "body": "", **deepcopy(translation)},
    }
    return rows


def _closing(rows: list[CarouselSlide]) -> CarouselSlide:
    return next(row for row in rows if row.slide_type == CLOSING)


def _record(row: CarouselSlide) -> dict[str, object]:
    return deepcopy(localized_from_slides([row])[0])


def _english(row: CarouselSlide) -> dict[str, object]:
    return cast(dict[str, object], (row.extras or {})[ENGLISH])


def _payload(record: dict[str, object], language: str) -> dict[str, object]:
    return cast(dict[str, object], record[f"presentation_{language}"])


def _findings(rows: list[CarouselSlide]) -> list[tuple[str, str, str | None]]:
    """The findings on the lists of the closing slide."""
    project = new_project(None)
    project.status = "completed"
    deck = open_deck(CarouselSource(project, rows, {}))
    number = _closing(rows).slide_number
    return [
        (each.code, each.field or "", each.locale)
        for each in slide_issues(deck, deck.current.slides)
        if each.slide_index == number
        and (each.field or "").startswith((ACTIONS, FEATURES))
    ]


@pytest.mark.parametrize(("corrected", "english"), [(True, DRAWN), (False, OLDER)])
def test_the_row_gets_one_list(corrected: bool, english: Items) -> None:
    """Scenario: A closing slide is stored with one list in each language"""
    extras = pack_extras(_data(corrected=corrected)) or {}
    stored = cast(dict[str, object], extras[ENGLISH])
    assert (extras[FEATURES], stored[FEATURES]) == (PT, english)
    assert ACTIONS not in extras
    assert ACTIONS not in stored


def test_writing_over_a_row_with_two_lists_leaves_one() -> None:
    """Scenario: A closing slide is stored with one list in each language"""
    before = _closing(_with_closing({ACTIONS: OLDER, FEATURES: OLDER}))
    extras = _merged_extras(before.extras, _data(corrected=True)) or {}
    stored = cast(dict[str, object], extras[ENGLISH])
    assert stored[FEATURES] == DRAWN
    assert ACTIONS not in stored


def test_a_row_with_two_lists_reads_as_drawn() -> None:
    """Scenario: A row that already has two English lists reads as it is drawn"""
    rows = _with_closing({ACTIONS: OLDER, FEATURES: DRAWN})
    record = _record(_closing(rows))
    for language, items in (("pt", PT), ("en", DRAWN)):
        assert _payload(record, language)[ACTIONS] == items
        assert FEATURES not in _payload(record, language)
    assert _findings(rows) == _findings(_with_closing({FEATURES: DRAWN}))
    assert POINT_EMPTY not in {code for code, _, _ in _findings(rows)}


def test_a_draft_with_the_english_of_a_row_reads_as_drawn() -> None:
    """Scenario: A row that already has two English lists reads as it is drawn"""
    draft: dict[str, object] = {
        "slide_type": CLOSING,
        "heading": "O que fazer agora",
        FEATURES: PT,
        ENGLISH: {"heading": "Now", ACTIONS: OLDER, FEATURES: DRAWN},
    }
    english = _payload(build_localized_slide(draft, slide_index=6), "en")
    assert english[ACTIONS] == DRAWN
    assert FEATURES not in english


@pytest.mark.parametrize("language", ["pt", "en"])
def test_a_saved_change_leaves_one_list(language: str) -> None:
    """Scenario: Saving such a row leaves one list"""
    row = _closing(_with_closing({ACTIONS: OLDER, FEATURES: DRAWN}))
    record = _record(row)
    _payload(record, language)["heading"] = "Agora"
    written = _english(slide_with_copy(row, record))
    assert written[FEATURES] == DRAWN
    assert ACTIONS not in written


def test_an_unchanged_row_is_not_touched() -> None:
    """Scenario: Saving such a row leaves one list"""
    row = _closing(_with_closing({ACTIONS: OLDER, FEATURES: DRAWN}))
    assert slide_with_copy(row, _record(row)) == row


def test_a_list_taken_out_does_not_return() -> None:
    """Scenario: Saving such a row leaves one list"""
    row = _closing(_with_closing({ACTIONS: OLDER, FEATURES: DRAWN}))
    record = _record(row)
    for language in ("pt", "en"):
        _payload(record, language).pop(ACTIONS)
    written = slide_with_copy(row, record)
    assert FEATURES not in (written.extras or {})
    assert {ACTIONS, FEATURES}.isdisjoint(_english(written))


def test_an_empty_point_still_holds() -> None:
    """Scenario: A really empty point still holds the slide"""
    emptied = deepcopy(DRAWN)
    emptied[1].update(title="", body="")
    findings = _findings(_with_closing({ACTIONS: OLDER, FEATURES: emptied}))
    held = {(field, lang) for code, field, lang in findings if code == POINT_EMPTY}
    assert held == {(f"{ACTIONS}[1].title", "en"), (f"{ACTIONS}[1].body", "en")}


def test_other_slides_keep_their_lists() -> None:
    """Scenario: A closing slide is stored with one list in each language"""
    translation: dict[str, object] = {ACTIONS: OLDER, FEATURES: DRAWN}
    assert stored_closing(translation, "content") == translation
    assert stored_closing({ACTIONS: OLDER}, CLOSING) == {FEATURES: OLDER}
