"""The facts a writer is given.

Gherkin: tests/features/text_changes_ae0777.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.known_facts import known_facts
from rag_backend.modules.business_profile import SEED_SOURCE_TYPE

pytestmark = pytest.mark.unit


# Scenario: The writer is told what it may not make up
def test_summaries_and_points_each_once() -> None:
    findings = [
        {"summary": " Um resumo. ", "key_points": ["Um ponto.", "", 3]},
        {"summary": "", "key_points": ["Art. 757", "Um ponto."]},
        {"summary": None, "key_points": "x"},
        "x",
    ]
    assert (
        known_facts({"research_findings": findings})
        == "- Um resumo.\n- Um ponto.\n- Art. 757"
    )


@pytest.mark.parametrize("nothing", [None, [], "x"])
def test_without_research_there_are_none(nothing: object) -> None:
    assert known_facts({"research_findings": nothing, "brief": nothing}) == ""


# Scenario: The writer is told what it may not make up
def test_the_studios_own_sources_are_there_whole() -> None:
    law = "Art. 797.\nHá prazo de dois anos."
    sources = [
        {"source_type": SEED_SOURCE_TYPE, "content": law},
        {"source_type": "document", "content": "Uma página."},
        {"source_type": SEED_SOURCE_TYPE},
    ]
    state: dict[str, object] = {
        "research_findings": [{"key_points": ["Art. 797."]}],
        "brief": {"sources": sources},
    }
    assert known_facts(state) == f"- Art. 797.\n\n{law}"
