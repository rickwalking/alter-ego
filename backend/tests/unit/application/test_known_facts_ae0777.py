"""The facts a writer is given.

Gherkin: tests/features/text_changes_ae0777.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.known_facts import (
    known_facts,
    known_pages,
)
from rag_backend.domain.models.source_page import SourcePage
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


# Scenario: The studio's own sources are read once (page_text_for_checkers_ae0810)
def test_the_pages_are_the_other_sources_with_a_text() -> None:
    address = "https://wiki.example.org/obras"
    sources = [
        {"source_type": SEED_SOURCE_TYPE, "content": "Art. 797."},
        {"source_type": "web_search", "content": " As obras. ", "url": address},
        {"source_type": "url", "content": address},
        {"source_type": "note", "content": f"Veja {address}"},
        {"source_type": "note", "content": None},
        {"source_type": "note", "content": "  "},
    ]
    assert known_pages({"brief": {"sources": sources}}) == (
        SourcePage(2, "As obras.", "wiki.example.org"),
        SourcePage(4, f"Veja {address}"),
    )


@pytest.mark.parametrize("nothing", [None, [], "x"])
def test_without_a_brief_there_are_no_pages(nothing: object) -> None:
    assert known_pages({"brief": nothing}) == ()
