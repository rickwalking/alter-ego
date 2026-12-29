"""The facts a writer is given.

Gherkin: tests/features/text_changes_ae0777.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.known_facts import known_facts

pytestmark = pytest.mark.unit


# Scenario: The writer is told what it may not make up
def test_summaries_and_points_each_once() -> None:
    findings = [
        {"summary": " Um resumo. ", "key_points": ["Um ponto.", "", 3]},
        {"summary": "", "key_points": ["Art. 757", "Um ponto."]},
        {"summary": None, "key_points": "x"},
        "x",
    ]
    assert known_facts(findings) == "- Um resumo.\n- Um ponto.\n- Art. 757"


@pytest.mark.parametrize("nothing", [None, [], "x"])
def test_without_research_there_are_none(nothing: object) -> None:
    assert known_facts(nothing) == ""
