"""An English date is one day for every reader.

Gherkin: tests/features/company_looks_and_sources_ae0825.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.application.services.carousel.content_gate_repair_targets import (
    FieldRepairTarget,
    apply_fixes,
)
from rag_backend.application.services.carousel.editorial_distribution_generation import (
    _generate_en_translations,
)
from rag_backend.application.services.carousel.owner_autofix_plan import (
    RetranslateTarget,
)
from rag_backend.application.services.carousel.owner_autofix_translate import (
    retranslate_bounded,
)
from rag_backend.domain.english_dates import with_clear_dates
from rag_backend.domain.language_parity import difference

_PT = "A lei vale desde 11/12/2025."
_DAY = "December 11, 2025"


# Scenario: An English date is one day for every reader
@pytest.mark.parametrize("written", ["11/12/2025", "12/11/2025"])
@pytest.mark.parametrize("source", [_PT, "Vale desde 11 de dezembro de 2025."])
def test_both_orders_are_the_day_of_the_portuguese(written: str, source: str) -> None:
    english = with_clear_dates(f"In force since {written}.", source)
    assert english == f"In force since {_DAY}."
    assert difference(source, english) == ""


# Scenario: An English date is one day for every reader
@pytest.mark.parametrize(
    ("written", "clear"),
    [
        ("25/12/2025", "December 25, 2025"),
        ("12/25/2025", "December 25, 2025"),
        ("03/03/2025", "March 3, 2025"),
    ],
)
def test_a_date_with_one_reading_needs_no_help(written: str, clear: str) -> None:
    assert with_clear_dates(written) == clear


# Scenario: An English date is one day for every reader
def test_the_closest_text_decides() -> None:
    both = "De 11/12/2025 a 12/11/2025."
    assert with_clear_dates("12/11/2025", _PT, both) == _DAY
    assert with_clear_dates("12/11/2025", "Sem data.", _PT) == _DAY


# Scenario: A date nothing explains stays as it is
@pytest.mark.parametrize(
    "text",
    ["Since 11/12/2025.", "On 45/45/2025.", "Open 24/7", "1/2 cup", "a/11/12/2025/b"],
)
def test_nothing_is_guessed(text: str) -> None:
    assert with_clear_dates(text, "Vale desde 01/02/2024 ou 31/02/2025.") == text


# Scenario: An English date is one day for every reader
async def test_two_slides_say_the_same_day() -> None:
    drafts: list[dict[str, object]] = [
        {"slide_index": 1, "heading": "Lei nova", "body": _PT},
        {
            "slide_index": 2,
            "heading": "Novo prazo",
            "body": "Conta desde 11/12/2025.",
            "features": [{"title": "Desde 11/12/2025", "body": "Vale já."}],
        },
    ]
    answer = {
        "slides_en": [
            {"slide_index": 1, "heading": "New law", "body": "Since 11/12/2025."},
            {
                "slide_index": 2,
                "heading": "New term",
                "body": "It counts from 12/11/2025.",
                "features": [{"title": "Since 12/11/2025", "body": "In force."}],
            },
        ]
    }
    llm = MagicMock(
        ainvoke=AsyncMock(return_value=MagicMock(content=json.dumps(answer)))
    )
    english = await _generate_en_translations(llm, drafts)
    assert english[1]["body"] == f"Since {_DAY}."
    assert english[2]["body"] == f"It counts from {_DAY}."
    assert f"Since {_DAY}" in str(english[2]["features"])


def _target(locale: str) -> FieldRepairTarget:
    return FieldRepairTarget(
        target_id="t",
        slide_index=2,
        locale=locale,
        field="body",
        text="old",
        problems=(),
    )


# Scenario: A repaired English text has the same dates
@pytest.mark.parametrize(
    ("locale", "key", "expected"),
    [("en", "presentation_en", _DAY), ("pt", "presentation_pt", "12/11/2025")],
)
def test_a_repaired_text_has_the_same_dates(
    locale: str, key: str, expected: str
) -> None:
    slides: list[dict[str, object]] = [
        {"slide_index": 1, "presentation_pt": {"heading": "Lei", "body": _PT}},
        {
            "slide_index": 2,
            "presentation_pt": {"heading": "A", "body": "antes"},
            "presentation_en": {"heading": "A", "body": "before"},
        },
    ]
    fixed = apply_fixes(slides, (_target(locale),), {"t": "Since 12/11/2025."})
    assert expected in str(fixed[1][key])


# Scenario: A repaired English text has the same dates
async def test_a_translated_text_has_the_same_dates() -> None:
    target = RetranslateTarget(slide_index=1, path="body", source=_PT)
    answer = {target.target_id: "In force since 12/11/2025."}
    translator = MagicMock(translate=AsyncMock(return_value=answer))
    found = await retranslate_bounded(translator, (target,))
    assert found.texts == {target.target_id: f"In force since {_DAY}."}
